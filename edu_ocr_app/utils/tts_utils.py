"""
Module 8 - Text-to-Speech Module
-----------------------------------
Converts the final educational text (translated/explained) into an MP3
audio file using gTTS, and saves it into the outputs/ folder so it can be
played back and downloaded from the web interface.
"""

import os
import uuid

from gtts import gTTS

# Friendly language name -> gTTS language code
TTS_LANG_CODES = {
    "English": "en",
    "Telugu": "te",
    "Hindi": "hi",
    "Tamil": "ta",
    "Kannada": "kn",
    "Malayalam": "ml",
    "Marathi": "mr",
    "Bengali": "bn",
    "Gujarati": "gu",
    "Urdu": "ur",
    "French": "fr",
    "Spanish": "es",
    "German": "de",
}

MAX_TTS_CHARS = 4500  # keep single requests reasonable


class TTSError(Exception):
    pass


def _resolve_code(language):
    if not language:
        return "en"
    return TTS_LANG_CODES.get(language, language.lower())


def text_to_speech(text, language="English", output_dir="outputs"):
    """
    Convert `text` to speech and save as an MP3 file.

    Returns the path to the generated audio file.
    """
    if not text or not text.strip():
        raise TTSError("No text was provided for speech synthesis.")

    os.makedirs(output_dir, exist_ok=True)
    lang_code = _resolve_code(language)
    trimmed_text = text[:MAX_TTS_CHARS]

    filename = f"speech_{uuid.uuid4().hex[:10]}.mp3"
    filepath = os.path.join(output_dir, filename)

    try:
        tts = gTTS(text=trimmed_text, lang=lang_code)
        tts.save(filepath)
    except ValueError as exc:
        raise TTSError(f"Language '{language}' is not supported for text-to-speech: {exc}")
    except Exception as exc:
        raise TTSError(
            f"Text-to-speech generation failed (check internet connection). Details: {exc}"
        )

    return filepath
