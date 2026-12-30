
import time
from deep_translator import GoogleTranslator


LANGUAGE_CODES = {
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


class TranslationError(Exception):
    pass


MAX_CHUNK = 1000
MAX_RETRIES = 3
RETRY_DELAY=10
CHUNK_DELAY=5


def _resolve_code(language):
    if not language:
        return "auto"

    language = language.strip()

    for name, code in LANGUAGE_CODES.items():
        if name.lower() == language.lower():
            return code

    return language.lower()


def _chunk_text(text, size=MAX_CHUNK):
    chunks = []

    while len(text) > size:
        split_at = text.rfind(" ", 0, size)

        if split_at <= 0:
            split_at = size

        chunks.append(text[:split_at].strip())
        text = text[split_at:].strip()

    if text:
        chunks.append(text)

    return chunks


def translate_text(
    text,
    source_language="auto",
    target_language="English"
):

    if not text or not text.strip():
        raise TranslationError("There is no text to translate.")

    src_code = _resolve_code(source_language)
    tgt_code = _resolve_code(target_language)

    if src_code == tgt_code:
        return text

    chunks = _chunk_text(text.strip())
    translated_chunks = []

    for index, chunk in enumerate(chunks):

        success = False
        last_error = None

        for attempt in range(MAX_RETRIES):

            try:
                translator = GoogleTranslator(
                    source=src_code,
                    target=tgt_code
                )

                result = translator.translate(chunk)

                if not result:
                    raise Exception("Empty translation received.")

                translated_chunks.append(result)
                success = True
                break

            except Exception as exc:
                last_error = exc

                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY * (attempt + 1))

        if not success:
            raise TranslationError(
                f"Translation failed for chunk {index + 1} "
                f"({source_language} -> {target_language}). "
                f"Please try again later. Details: {last_error}"
            ) from last_error

        if index < len(chunks) - 1:
            time.sleep(CHUNK_DELAY)

    return "\n".join(translated_chunks).strip()
