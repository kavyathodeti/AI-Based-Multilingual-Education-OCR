"""
AI-Based Multilingual Education Through OCR
=============================================
Main Flask application. Wires together the independent modules in utils/
following the pipeline:

User -> Upload -> Preprocessing -> OCR -> Language Detection -> Translation
     -> AI Explanation/Summary -> Text-to-Speech -> Export -> Final Output

Each pipeline step is exposed as its own endpoint (so the UI has separate
OCR / Translate / Explain / TTS / Download buttons) and results for a
document are kept in an in-memory SESSIONS store keyed by a doc_id, which
is enough for a single-user local / classroom demo.

Run with:  python app.py
"""

import os
import uuid
import traceback

from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from utils.ocr_utils import extract_text_from_file, OCRError, LANG_MAP as OCR_LANG_MAP
from utils.lang_detect_utils import detect_language, LanguageDetectionError
from utils.translate_utils import translate_text, TranslationError, LANGUAGE_CODES
from utils.ai_utils import generate_explanation, AIExplanationError
from utils.tts_utils import text_to_speech, TTSError, TTS_LANG_CODES
from utils.export_utils import export_to_pdf, export_to_docx, ExportError

load_dotenv()  # loads ANTHROPIC_API_KEY etc. from a local .env file if present

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "pdf"}
MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20 MB

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

# In-memory store of per-document results. Fine for a local demo/project;
# swap for a real database/session store for multi-user production use.
SESSIONS = {}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def error_response(message, status=400):
    return jsonify({"success": False, "error": message}), status


@app.route("/")
def index():
    return render_template(
        "index.html",
        languages=sorted(LANGUAGE_CODES.keys()),
        ocr_languages=sorted(OCR_LANG_MAP.keys()),
        tts_languages=sorted(TTS_LANG_CODES.keys()),
    )


# ---------------------------------------------------------------------------
# Step 1-6: Upload, validate, preprocess (inside ocr_utils), OCR, detect lang
# ---------------------------------------------------------------------------
@app.route("/upload", methods=["POST"])
def upload():
    try:
        if "file" not in request.files:
            return error_response("No file was uploaded.")

        file = request.files["file"]
        if file.filename == "":
            return error_response("No file was selected.")

        if not allowed_file(file.filename):
            return error_response("Unsupported file type. Please upload JPG, JPEG, PNG or PDF.")

        file_bytes = file.read()
        if not file_bytes:
            return error_response("The uploaded file is empty.")

        filename = secure_filename(file.filename)
        ocr_lang_choice = request.form.get("ocr_language", "English")
        ocr_lang_code = OCR_LANG_MAP.get(ocr_lang_choice, "eng")

        # Save a copy of the original upload
        saved_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex[:8]}_{filename}")
        with open(saved_path, "wb") as f:
            f.write(file_bytes)

        # Steps 2-5: preprocessing (PDF->image, denoise, threshold...) + OCR
        try:
            ocr_text = extract_text_from_file(file_bytes, filename, ocr_lang=ocr_lang_code)
        except OCRError as exc:
            return error_response(f"OCR failed: {exc}")

        # Step 6: language detection
        try:
            detected = detect_language(ocr_text)
        except LanguageDetectionError as exc:
            detected = {"code": "unknown", "name": "Unknown"}

        doc_id = uuid.uuid4().hex
        SESSIONS[doc_id] = {
            "filename": filename,
            "ocr_text": ocr_text,
            "detected_language": detected["name"],
            "translated_text": "",
            "explanation": "",
            "summary": "",
            "points": [],
            "audio_path": "",
        }

        return jsonify({
            "success": True,
            "doc_id": doc_id,
            "ocr_text": ocr_text,
            "detected_language": detected["name"],
        })

    except Exception:
        traceback.print_exc()
        return error_response("An unexpected error occurred while processing the upload.", 500)


# ---------------------------------------------------------------------------
# Step 7-8: Translation
# ---------------------------------------------------------------------------
@app.route("/translate", methods=["POST"])
def translate():
    try:
        data = request.get_json(force=True, silent=True) or {}
        doc_id = data.get("doc_id")
        source_language = data.get("source_language", "auto")
        target_language = data.get("target_language", "English")
        # allow translating either the raw OCR text or user-edited text
        text_override = data.get("text")

        session = SESSIONS.get(doc_id)
        if not session:
            return error_response("Document session not found. Please upload the file again.")

        source_text = text_override if text_override is not None else session["ocr_text"]

        try:
            translated = translate_text(source_text, source_language, target_language)
        except TranslationError as exc:
            return error_response(f"Translation failed: {exc}")

        session["translated_text"] = translated
        return jsonify({"success": True, "translated_text": translated})

    except Exception:
        traceback.print_exc()
        return error_response("An unexpected error occurred during translation.", 500)


# ---------------------------------------------------------------------------
# Step 9: AI Explanation / Summary / Important Points
# ---------------------------------------------------------------------------
@app.route("/explain", methods=["POST"])
def explain():
    try:
        data = request.get_json(force=True, silent=True) or {}
        doc_id = data.get("doc_id")
        text_override = data.get("text")

        session = SESSIONS.get(doc_id)
        if not session:
            return error_response("Document session not found. Please upload the file again.")

        source_text = text_override if text_override is not None else (
            session["translated_text"] or session["ocr_text"]
        )

        try:
            result = generate_explanation(source_text)
        except AIExplanationError as exc:
            return error_response(f"AI explanation failed: {exc}")

        session["explanation"] = result["explanation"]
        session["summary"] = result["summary"]
        session["points"] = result["points"]

        return jsonify({"success": True, **result})

    except Exception:
        traceback.print_exc()
        return error_response("An unexpected error occurred while generating the explanation.", 500)


# ---------------------------------------------------------------------------
# Step 10: Text-to-Speech
# ---------------------------------------------------------------------------
@app.route("/tts", methods=["POST"])
def tts():
    try:
        data = request.get_json(force=True, silent=True) or {}
        doc_id = data.get("doc_id")
        language = data.get("language", "English")
        text_override = data.get("text")

        session = SESSIONS.get(doc_id)
        if not session:
            return error_response("Document session not found. Please upload the file again.")

        source_text = text_override if text_override is not None else (
            session["explanation"] or session["translated_text"] or session["ocr_text"]
        )

        try:
            audio_path = text_to_speech(source_text, language=language, output_dir=OUTPUT_DIR)
        except TTSError as exc:
            return error_response(f"Text-to-speech failed: {exc}")

        session["audio_path"] = audio_path
        audio_filename = os.path.basename(audio_path)
        return jsonify({"success": True, "audio_url": f"/audio/{audio_filename}"})

    except Exception:
        traceback.print_exc()
        return error_response("An unexpected error occurred during text-to-speech generation.", 500)


@app.route("/audio/<filename>")
def serve_audio(filename):
    path = os.path.join(OUTPUT_DIR, secure_filename(filename))
    if not os.path.exists(path):
        return error_response("Audio file not found.", 404)
    return send_file(path, mimetype="audio/mpeg")


# ---------------------------------------------------------------------------
# Step 11-12: Export / Download
# ---------------------------------------------------------------------------
@app.route("/download/<doc_id>/<filetype>")
def download(doc_id, filetype):
    session = SESSIONS.get(doc_id)
    if not session:
        return error_response("Document session not found. Please upload the file again.", 404)

    try:
        if filetype == "pdf":
            path = export_to_pdf(session, output_dir=OUTPUT_DIR)
            return send_file(path, as_attachment=True, download_name="educational_output.pdf")

        if filetype == "docx":
            path = export_to_docx(session, output_dir=OUTPUT_DIR)
            return send_file(path, as_attachment=True, download_name="educational_output.docx")

        if filetype == "mp3":
            if not session.get("audio_path") or not os.path.exists(session["audio_path"]):
                return error_response("No audio has been generated yet.")
            return send_file(session["audio_path"], as_attachment=True,
                              download_name="educational_output.mp3")

        return error_response("Unsupported export type. Use pdf, docx or mp3.")

    except ExportError as exc:
        return error_response(f"Export failed: {exc}")
    except Exception:
        traceback.print_exc()
        return error_response("An unexpected error occurred during export.", 500)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
