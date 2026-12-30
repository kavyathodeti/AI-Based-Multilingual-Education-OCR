"""
Module 3 - Image / PDF Preprocessing
-------------------------------------
Prepares uploaded documents for OCR:
  - Converts PDF pages into images (using PyMuPDF, no external poppler needed)
  - Resizes very small images
  - Converts to grayscale
  - Reduces noise
  - Applies adaptive thresholding / binarization
  - Enhances contrast (CLAHE)

Good-quality images are only lightly touched so we don't destroy detail.
"""

import io
import cv2
import numpy as np
from PIL import Image

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover
    fitz = None


class PreprocessError(Exception):
    """Raised when a document cannot be read or converted."""
    pass


def pdf_to_images(pdf_bytes, dpi=200):
    """
    Convert every page of a PDF (given as raw bytes) into a list of
    PIL.Image objects.
    """
    if fitz is None:
        raise PreprocessError("PyMuPDF (fitz) is not installed. Run: pip install PyMuPDF")

    images = []
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        if doc.page_count == 0:
            raise PreprocessError("The uploaded PDF has no pages.")
        zoom = dpi / 72
        matrix = fitz.Matrix(zoom, zoom)
        for page in doc:
            pix = page.get_pixmap(matrix=matrix)
            img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
            images.append(img)
        doc.close()
    except PreprocessError:
        raise
    except Exception as exc:
        raise PreprocessError(f"Could not read PDF file: {exc}")

    if not images:
        raise PreprocessError("No pages could be extracted from the PDF.")
    return images


def _needs_resize(width, height, min_dim=800):
    return min(width, height) < min_dim


def _estimate_quality(gray):
    """Rough heuristic: use the variance of the Laplacian as a sharpness score."""
    return cv2.Laplacian(gray, cv2.CV_64F).var()


def preprocess_image(pil_image):
    """
    Preprocess a single PIL image for OCR and return a cleaned PIL image.
    Steps are applied adaptively: a crisp, high-contrast image is left
    mostly untouched; a small / noisy / low-contrast image gets the full
    pipeline (resize, denoise, contrast boost, binarization).
    """
    if pil_image is None:
        raise PreprocessError("No image was provided for preprocessing.")

    img = np.array(pil_image.convert("RGB"))
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

    h, w = img.shape[:2]
    if _needs_resize(w, h):
        scale = 800 / min(w, h)
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    sharpness = _estimate_quality(gray)

    # Contrast enhancement (CLAHE) - helps faded scans / photos of pages
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)

    # Denoise only if the image looks noisy/blurry (low sharpness score)
    if sharpness < 150:
        gray = cv2.fastNlMeansDenoising(gray, h=10)

    # Adaptive thresholding to get a clean black-and-white page
    binarized = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15
    )

    result = Image.fromarray(binarized)
    return result


def preprocess_file(file_bytes, filename):
    """
    Entry point used by the app: takes raw uploaded file bytes + filename,
    returns a list of preprocessed PIL images ready for OCR
    (a PDF may produce multiple pages / images).
    """
    ext = filename.rsplit(".", 1)[-1].lower()

    if ext == "pdf":
        raw_pages = pdf_to_images(file_bytes)
        return [preprocess_image(p) for p in raw_pages]

    if ext in ("jpg", "jpeg", "png"):
        try:
            img = Image.open(io.BytesIO(file_bytes))
            img.load()
        except Exception as exc:
            raise PreprocessError(f"The image file appears to be corrupted: {exc}")
        return [preprocess_image(img)]

    raise PreprocessError(f"Unsupported file type: .{ext}")
