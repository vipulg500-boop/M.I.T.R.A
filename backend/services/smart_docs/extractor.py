from pathlib import Path

import fitz  # PyMuPDF
from docx import Document
from services.smart_docs.ocr import ocr_pdf, ocr_image

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".jpg", ".jpeg", ".png"}


class UnsupportedDocumentError(Exception):
    """Raised when Smart Docs receives an unsupported file type."""
    pass


def extract_pdf(file_path: Path) -> dict:
    """
    Extract a PDF automatically.

    Strategy:
    1. Attempt native text extraction.
    2. Detect image/scanned PDFs.
    3. Automatically fall back to OCR.
    """

    pages = []
    empty_pages = 0

    with fitz.open(file_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()

            if not text:
                empty_pages += 1

            pages.append(
                {
                    "page": page_number,
                    "text": text,
                }
            )

    full_text = "\n\n".join(
        page["text"]
        for page in pages
        if page["text"]
    )

    page_count = len(pages)

    scanned_document = (
        page_count > 0
        and empty_pages / page_count >= 0.8
    )

    # Automatic OCR fallback
    if scanned_document:
        ocr_result = ocr_pdf(file_path)

        ocr_result["scanned_document"] = True
        ocr_result["native_empty_pages"] = empty_pages

        return ocr_result

    return {
        "extraction_method": "pymupdf",
        "page_count": page_count,
        "empty_page_count": empty_pages,
        "scanned_document": False,
        "requires_ocr": False,
        "pages": pages,
        "text": full_text,
    }

def extract_docx(file_path: Path) -> dict:
    """Extract paragraphs and tables from a DOCX file."""

    document = Document(file_path)

    paragraphs = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    tables = []

    for table_number, table in enumerate(document.tables, start=1):
        rows = []

        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append(cells)

        tables.append(
            {
                "table_number": table_number,
                "rows": rows,
            }
        )

    text_parts = list(paragraphs)

    for table in tables:
        for row in table["rows"]:
            text_parts.append(" | ".join(row))

    return {
        "extraction_method": "python-docx",
        "paragraph_count": len(paragraphs),
        "table_count": len(tables),
        "paragraphs": paragraphs,
        "tables": tables,
        "text": "\n".join(text_parts),
    }


def extract_image(file_path: Path) -> dict:
    """
    Extract text from JPG/JPEG/PNG using OCR.
    """

    result = ocr_image(file_path)

    result["scanned_document"] = True

    return result

def extract_document(file_path: str) -> dict:
    """Route a document to the correct extractor."""

    path = Path(file_path)
    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedDocumentError(
            f"Unsupported document type: {extension}"
        )

    if extension == ".pdf":
        return extract_pdf(path)

    if extension == ".docx":
        return extract_docx(path)

    if extension in {".jpg", ".jpeg", ".png"}:
        return extract_image(path)

    raise UnsupportedDocumentError(
        f"No extractor available for {extension}"
    )