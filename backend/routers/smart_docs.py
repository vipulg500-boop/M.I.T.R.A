import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from services.smart_docs.extractor import (
    SUPPORTED_EXTENSIONS,
    UnsupportedDocumentError,
    extract_document,
)
from services.smart_docs.classifier import classify_document
from services.admin_security import require_admin
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db

from services.smart_docs.schema_mapper import map_document
from services.smart_docs.validator import validate_holiday_records
from services.smart_docs.review_service import create_review

router = APIRouter(
    prefix="/smart-docs",
    tags=["Smart Docs"],
    dependencies=[Depends(require_admin)],
)


BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a document and extract its contents.

    Phase 1:
    - PDF text extraction
    - DOCX paragraph extraction
    - DOCX table extraction
    - image upload acceptance
    """

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename supplied.",
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=(
                f"Unsupported file type '{extension}'. "
                "Supported types: PDF, DOCX, JPG, JPEG, PNG."
            ),
        )

    # Generate our own filename rather than trusting the uploaded filename.
    document_id = str(uuid.uuid4())

    saved_filename = f"{document_id}{extension}"
    saved_path = UPLOAD_DIR / saved_filename

    try:
        with saved_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = saved_path.stat().st_size

        if file_size > MAX_FILE_SIZE:
            saved_path.unlink(missing_ok=True)

            raise HTTPException(
                status_code=413,
                detail="File exceeds the 10 MB upload limit.",
            )

        if file_size == 0:
            saved_path.unlink(missing_ok=True)

            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        extraction = extract_document(str(saved_path))

        classification = classify_document(extraction.get("text", ""))
        mapping = map_document(
            document_type=classification["document_type"],
            text=extraction.get("text", ""),
            pages=extraction.get("pages", []),
        )

        validation = None
        review_id = None
        review_status = None

        if classification["document_type"] == "holiday_circular":
            validation = validate_holiday_records(
                mapping.get("records", [])
            )

            if validation["ready_for_review"]:
                review = await create_review(
                    db=db,
                    document_id=document_id,
                    filename=file.filename,
                    document_type=classification["document_type"],
                    extracted_data={
                        "classification": classification,
                        "mapping": mapping,
                        "validation": validation,
                    },
                )

                review_id = review.id
                review_status = review.status

        return {
            "status": "success",
            "document_id": document_id,
            "filename": file.filename,
            "file_type": extension.lstrip("."),
            "file_size_bytes": file_size,
            "classification": classification,
            "extraction": extraction,
            "mapping": mapping,
            "validation": validation,
            "review_id": review_id,
            "review_status": review_status,
        }
    except HTTPException:
        raise

    except UnsupportedDocumentError as exc:
        saved_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=415,
            detail=str(exc),
        )

    except Exception as exc:
        saved_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail=f"Document extraction failed: {str(exc)}",
        )

    finally:
        await file.close()