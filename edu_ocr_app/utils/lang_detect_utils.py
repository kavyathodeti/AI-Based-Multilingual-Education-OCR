"""
Module 5 - Language Detection
-------------------------------
Detects the language of OCR-extracted text. Prioritizes clear identification
of English and Telugu for the first implementation, while remaining generic
enough to report any language langdetect supports (so Hindi, Tamil, etc.
work automatically once you add their Tesseract packs).
"""

from langdetect import detect, DetectorFactory, LangDetectException

# Make results reproducible between runs
DetectorFactory.seed = 0

# ISO 639-1 code -> friendly display name.
# Extend this map to "officially" support more languages later.
LANGUAGE_NAMES = {
    "en": "English",
    "te": "Telugu",
    "hi": "Hindi",
    "ta": "Tamil",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "bn": "Bengali",
    "gu": "Gujarati",
    "ur": "Urdu",
    "fr": "French",
    "es": "Spanish",
    "de": "German",
}


class LanguageDetectionError(Exception):
    pass


def detect_language(text):
    """
    Detect the language of the given text.

    Returns a dict:
        {"code": "en", "name": "English"}
    """
    if not text or not text.strip():
        raise LanguageDetectionError("No text available to detect language from.")

    try:
        code = detect(text)
    except LangDetectException as exc:
        raise LanguageDetectionError(f"Could not detect language: {exc}")

    name = LANGUAGE_NAMES.get(code, code.upper())
    return {"code": code, "name": name}


def display_detected_language(text):
    """Convenience helper returning the exact 'Detected Language: X' string."""
    result = detect_language(text)
    return f"Detected Language: {result['name']}"
