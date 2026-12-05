from pathlib import Path
import io
import logging
import traceback

import fitz
import numpy as np
from PIL import Image
from rapidocr import RapidOCR


logger = logging.getLogger(__name__)

# Load OCR model once when the module is imported.
# We do NOT want to reload the model for every page.
ocr_engine = RapidOCR()


def _has_items(value) -> bool:
    """
    NumPy-safe emptiness check.

    Never use `if value` / `if not value` on RapidOCR outputs: NumPy arrays
    raise "truth value of an array is ambiguous" for more than one element.
    """

    if value is None:
        return False

    try:
        return len(value) > 0
    except TypeError:
        return False


def _prepare_image(image: Image.Image) -> np.ndarray:
    """Convert a PIL image to an RGB NumPy array for RapidOCR."""

    if image.mode != "RGB":
        image = image.convert("RGB")

    return np.array(image)


def _normalize_box(box) -> list:
    """Convert any (4, 2) box (list or NumPy) into plain float lists."""

    return [
        [float(point[0]), float(point[1])]
        for point in box
    ]


def _extract_ocr_blocks(result) -> list:
    """
    Extract OCR text together with its bounding-box coordinates.

    Each block contains:
    - text
    - box: four corner coordinates
    """

    if result is None:
        return []

    blocks = []

    # Current RapidOCR output format (RapidOCROutput)
    if hasattr(result, "txts") and hasattr(result, "boxes"):

        texts = result.txts
        boxes = result.boxes

        if not _has_items(texts) or not _has_items(boxes):
            return []

        for text, box in zip(texts, boxes):
            clean_text = str(text).strip()

            if not clean_text:
                continue

            blocks.append({
                "text": clean_text,
                "box": _normalize_box(box),
            })

        return blocks

    # Compatibility fallback for older RapidOCR versions
    if isinstance(result, tuple):
        result = result[0]

    if not _has_items(result):
        return []

    for item in result:
        try:
            box, text = item[0], item[1]
            clean_text = str(text).strip()

            if not clean_text:
                continue

            blocks.append({
                "text": clean_text,
                "box": _normalize_box(box),
            })

        except (IndexError, TypeError, ValueError):
            continue

    return blocks


def _ocr_pil_image(image: Image.Image) -> str:
    """Run OCR on one PIL image."""

    try:
        result = ocr_engine(_prepare_image(image))

        logger.debug("OCR result type: %s", type(result))

        if result is None:
            return ""

        # Current versions provide a txts collection on the output object.
        if hasattr(result, "txts"):
            txts = result.txts

            if not _has_items(txts):
                return ""

            return "\n".join(
                str(text).strip()
                for text in txts
                if str(text).strip()
            )

        # Compatibility fallback for older return structures.
        if isinstance(result, tuple):
            result = result[0]

        if not _has_items(result):
            return ""

        lines = []

        for item in result:
            try:
                text = item[1]
                if text is not None and str(text).strip():
                    lines.append(str(text).strip())
            except (IndexError, TypeError):
                continue

        return "\n".join(lines)

    except Exception as e:
        logger.error(
            "[OCR ERROR] _ocr_pil_image failed: %s: %s",
            type(e).__name__,
            e,
        )
        traceback.print_exc()
        raise


def _ocr_pil_image_with_blocks(image: Image.Image) -> dict:
    """Run OCR and return text with bounding boxes."""

    try:
        result = ocr_engine(_prepare_image(image))

        logger.debug("OCR completed")

        blocks = _extract_ocr_blocks(result)

        logger.debug("Extracted %d blocks", len(blocks))

        text = "\n".join(
            block["text"] for block in blocks
        )

        return {
            "text": text,
            "blocks": blocks,
        }

    except Exception as e:
        logger.error(
            "[OCR ERROR] _ocr_pil_image_with_blocks failed: %s: %s",
            type(e).__name__,
            e,
        )
        traceback.print_exc()
        raise


def ocr_pdf(file_path: Path) -> dict:
    """
    OCR an image-based PDF page by page.

    Uses controlled rendering resolution and preserves page-level
    provenance for later AI classification and schema mapping.
    """

    pages = []

    document = fitz.open(file_path)
    total_pages = len(document)

    print(
        f"[SMART DOCS] Starting OCR: "
        f"{file_path.name} ({total_pages} pages)",
        flush=True,
    )

    try:
        for index, page in enumerate(document):
            page_number = index + 1

            print(
                f"[SMART DOCS] Processing page "
                f"{page_number}/{total_pages}...",
                flush=True,
            )

            try:
                # 1.5x was successful on our test document and is
                # considerably lighter than the original 2x rendering.
                matrix = fitz.Matrix(1.5, 1.5)

                pixmap = page.get_pixmap(
                    matrix=matrix,
                    alpha=False,
                )

                image = Image.open(
                    io.BytesIO(pixmap.tobytes("png"))
                )

                try:
                    ocr_result = _ocr_pil_image_with_blocks(image)
                finally:
                    image.close()

                text = ocr_result["text"]
                blocks = ocr_result["blocks"]

                pages.append(
                    {
                        "page": page_number,
                        "text": text,
                        "character_count": len(text),
                        "image_width": pixmap.width,
                        "image_height": pixmap.height,
                        "blocks": blocks,
                        "block_count": len(blocks),
                    }
                )

                print(
                    f"[SMART DOCS] Page {page_number}/{total_pages} "
                    f"complete — {len(text)} characters, "
                    f"{len(blocks)} blocks",
                    flush=True,
                )

            except Exception as e:
                logger.error(
                    "[SMART DOCS] OCR failed on page %d/%d of %s: %s: %s",
                    page_number,
                    total_pages,
                    file_path.name,
                    type(e).__name__,
                    e,
                )
                traceback.print_exc()
                raise

    finally:
        document.close()

    full_text = "\n\n".join(
        f"--- PAGE {page['page']} ---\n{page['text']}"
        for page in pages
        if page["text"]
    )

    successful_pages = sum(
        1 for page in pages
        if page["text"].strip()
    )

    print(
        f"[SMART DOCS] OCR finished: "
        f"{successful_pages}/{total_pages} pages contained text.",
        flush=True,
    )

    return {
        "extraction_method": "rapidocr",
        "page_count": total_pages,
        "ocr_pages": successful_pages,
        "requires_ocr": False,
        "pages": pages,
        "text": full_text,
    }


def ocr_image(file_path: Path) -> dict:
    """Perform OCR on JPG/JPEG/PNG documents."""

    try:
        image = Image.open(file_path)

        try:
            ocr_result = _ocr_pil_image_with_blocks(image)

            text = ocr_result["text"]
            blocks = ocr_result["blocks"]  # noqa: F841 (kept for provenance)
        finally:
            image.close()

    except Exception as e:
        logger.error(
            "[SMART DOCS] Image OCR failed for %s: %s: %s",
            file_path,
            type(e).__name__,
            e,
        )
        traceback.print_exc()
        raise

    return {
        "extraction_method": "rapidocr",
        "requires_ocr": False,
        "text": text,
    }