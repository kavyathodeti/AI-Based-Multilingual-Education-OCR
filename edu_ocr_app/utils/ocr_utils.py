"""
Module 4 - OCR Module
----------------------
Wraps Tesseract OCR (via pytesseract). Supports English out of the box and
is structured so additional Tesseract language packs (Telugu 'tel', Hindi
'hin', Tamil 'tam', ...) can be plugged in simply by installing the
corresponding tessdata files and adding the code to LANG_MAP.

Usage:
    from utils.ocr_utils import extract_text_from_file
    text = extract_text_from_file(file_bytes, filename, ocr_lang="eng")
"""

import re
import pytesseract

from .preprocess_utils import preprocess_file, PreprocessError


class OCRError(Exception):
    """Raised when OCR extraction fails."""
    pass


# Maps a friendly name to a Tesseract language code.
# Extend this dictionary (and install the matching tessdata file) to
# support more languages, e.g. "Telugu": "tel", "Hindi": "hin".
LANG_MAP = {
    "English": "eng",
    "Telugu": "tel",
    "Hindi": "hin",
    "Tamil": "tam",
    "Auto": "eng+tel+hin+tam",
}


def _clean_text(raw_text):
    """Collapse excess whitespace/newlines produced by OCR into readable text."""
    if not raw_text:
        return ""
    text = raw_text.replace("\x0c", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_image(pil_image, ocr_lang="eng"):
    """Run Tesseract on a single preprocessed PIL image and return clean text."""
    try:
        raw_text = pytesseract.image_to_string(pil_image, lang=ocr_lang)
    except pytesseract.TesseractNotFoundError:
        raise OCRError(
            "Tesseract OCR engine was not found on this system. "
            "Install it first, e.g. 'sudo apt install tesseract-ocr'."
        )
    except pytesseract.TesseractError as exc:
        # Commonly happens when a language pack (e.g. tel/hin) isn't installed
        raise OCRError(
            f"OCR failed for language '{ocr_lang}'. Make sure the matching "
            f"Tesseract language pack is installed. Details: {exc}"
        )
    except Exception as exc:
        raise OCRError(f"Unexpected OCR failure: {exc}")

    return _clean_text(raw_text)


def extract_text_from_file(file_bytes, filename, ocr_lang="eng"):
    """
    Full OCR pipeline for one uploaded file (image or PDF):
      1. Preprocess (handles PDF -> image conversion internally)
      2. Run Tesseract on every page/image
      3. Concatenate and clean the text

    Returns clean, editable text (str). Raises OCRError on failure.
    """
    if not file_bytes:
        raise OCRError("The uploaded file is empty.")

    try:
        images = preprocess_file(file_bytes, filename)
    except PreprocessError as exc:
        raise OCRError(str(exc))

    page_texts = []
    for idx, img in enumerate(images, start=1):
        text = extract_text_from_image(img, ocr_lang=ocr_lang)
        if text:
            label = f"\n\n--- Page {idx} ---\n\n" if len(images) > 1 else ""
            page_texts.append(f"{label}{text}")

    full_text = _clean_text("".join(page_texts))

    if not full_text:
        raise OCRError(
            "No readable text could be extracted. The document may be blank, "
            "too low-quality, or in an unsupported script."
        )

    return full_text
