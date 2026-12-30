# AI-Based Multilingual Education Through OCR

A working Flask web application, based on the paper **"Multilingual Education
through Optical Character Recognition (OCR) and AI"**, that lets a student
upload an educational image or PDF, extracts the text with OCR, detects the
source language, translates it, generates a simple AI explanation/summary,
converts the result to speech, and lets the user download everything.

## 1. Base-Paper Alignment

The base paper describes six major components: multilingual OCR, AI-powered
teaching, NLP, a knowledge graph, a recommendation engine and a user
interface. **This student implementation deliberately focuses on the
components that are fully implemented and demonstrable**:

| Base paper component        | Status in this project                                   |
|------------------------------|------------------------------------------------------------|
| Multilingual OCR              | ✅ Implemented (`utils/ocr_utils.py`, Tesseract)            |
| NLP-based text processing     | ✅ Implemented (language detection, translation, summarization) |
| AI-powered teaching assistance| ✅ Implemented as explanation/summary/points (`utils/ai_utils.py`) |
| User-friendly interface       | ✅ Implemented (Flask + HTML/CSS/JS)                        |
| Accessibility (audio output)  | ✅ Implemented (`utils/tts_utils.py`)                       |
| Knowledge graph                | ❌ Not implemented — out of scope for this build            |
| Recommendation engine          | ❌ Not implemented — out of scope for this build            |

This project does **not** claim the knowledge graph or recommendation engine
exist; only the components with actual working code above are presented as
implemented.

## 2. System Architecture

```
USER
 │
 ▼
USER INTERFACE (Flask + HTML/JS)
 │
 ▼
UPLOAD MODULE  (validate file type/size)
 │
 ▼
PREPROCESSING MODULE  (PDF→image, grayscale, denoise, threshold, contrast)
 │
 ▼
OCR MODULE  (Tesseract OCR)
 │
 ▼
LANGUAGE DETECTION  (langdetect)
 │
 ▼
TRANSLATION MODULE  (deep-translator / Google Translate)
 │
 ▼
AI EXPLANATION & SUMMARY  (Claude API if configured, else offline summarizer)
 │
 ▼
TEXT-TO-SPEECH  (gTTS)
 │
 ▼
EXPORT MODULE  (PDF / DOCX / MP3)
 │
 ▼
FINAL EDUCATIONAL OUTPUT
```

### Module-level architecture

```mermaid
flowchart TD
    UI[Module 1: Web UI<br/>templates/index.html + app.js] --> UP[Module 2: Upload & Validation<br/>app.py /upload]
    UP --> PRE[Module 3: Preprocessing<br/>utils/preprocess_utils.py]
    PRE --> OCR[Module 4: OCR<br/>utils/ocr_utils.py]
    OCR --> LD[Module 5: Language Detection<br/>utils/lang_detect_utils.py]
    LD --> TR[Module 6: Translation<br/>utils/translate_utils.py]
    TR --> AI[Module 7: AI Explanation/Summary<br/>utils/ai_utils.py]
    AI --> TTS[Module 8: Text-to-Speech<br/>utils/tts_utils.py]
    TTS --> EXP[Module 9: Export<br/>utils/export_utils.py]
    EXP --> OUT[Module 10: Result Display<br/>index.html result sections]
```

### Use-case diagram

```mermaid
flowchart LR
    Student((Student))
    Student --> UC1[Upload document]
    Student --> UC2[Run OCR]
    Student --> UC3[Select target language]
    Student --> UC4[Translate text]
    Student --> UC5[Get AI explanation & summary]
    Student --> UC6[Listen to audio]
    Student --> UC7[Download PDF / DOCX / MP3]
```

### Activity diagram

```mermaid
flowchart TD
    A[Start] --> B[Upload image/PDF]
    B --> C{Valid file?}
    C -- No --> Z1[Show error message]
    C -- Yes --> D{Is PDF?}
    D -- Yes --> E[Convert pages to images]
    D -- No --> F[Use image directly]
    E --> G[Preprocess image]
    F --> G[Preprocess image]
    G --> H[Run OCR]
    H --> I{Text extracted?}
    I -- No --> Z2[Show OCR error]
    I -- Yes --> J[Detect language]
    J --> K[User selects target language]
    K --> L[Translate text]
    L --> M[Generate AI explanation/summary/points]
    M --> N[Convert to speech]
    N --> O[Display all results]
    O --> P[User downloads PDF/DOCX/MP3]
    P --> Q[End]
```

### Sequence diagram

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Web UI
    participant S as Flask Server
    participant OCRm as OCR Module
    participant LDm as Lang Detection
    participant TRm as Translation
    participant AIm as AI Explanation
    participant TTSm as TTS Module
    participant EXPm as Export Module

    U->>UI: Upload file, click "Run OCR"
    UI->>S: POST /upload
    S->>OCRm: preprocess + extract_text_from_file()
    OCRm-->>S: OCR text
    S->>LDm: detect_language(text)
    LDm-->>S: detected language
    S-->>UI: OCR text + detected language

    U->>UI: Click "Translate"
    UI->>S: POST /translate
    S->>TRm: translate_text()
    TRm-->>S: translated text
    S-->>UI: translated text

    U->>UI: Click "Explain / Summarize"
    UI->>S: POST /explain
    S->>AIm: generate_explanation()
    AIm-->>S: explanation, summary, points
    S-->>UI: explanation, summary, points

    U->>UI: Click "Generate Audio"
    UI->>S: POST /tts
    S->>TTSm: text_to_speech()
    TTSm-->>S: audio file path
    S-->>UI: audio URL

    U->>UI: Click "Download PDF/DOCX/MP3"
    UI->>S: GET /download/<doc_id>/<type>
    S->>EXPm: export_to_pdf() / export_to_docx()
    EXPm-->>S: file path
    S-->>U: file download
```

## 3. Project Folder Structure

```
edu_ocr_app/
│
├── app.py                      # Main Flask application (routes/pipeline)
├── requirements.txt
├── .env.example                 # Copy to .env and fill in optional API key
├── README.md
├── TEST_CASES.md
│
├── utils/
│   ├── preprocess_utils.py      # Module 3: PDF/image preprocessing
│   ├── ocr_utils.py             # Module 4: OCR (Tesseract)
│   ├── lang_detect_utils.py     # Module 5: Language detection
│   ├── translate_utils.py       # Module 6: Translation
│   ├── ai_utils.py              # Module 7: AI explanation/summary
│   ├── tts_utils.py             # Module 8: Text-to-speech
│   └── export_utils.py          # Module 9: PDF/DOCX export
│
├── uploads/                     # Uploaded files are temporarily stored here
├── outputs/                     # Generated PDFs/DOCX/MP3 are stored here
├── static/
│   ├── css/style.css
│   └── js/app.js
└── templates/
    └── index.html               # Module 1: Web UI + Module 10: result display
```

## 4. Installation Instructions

### 4.1 System dependencies

Tesseract OCR must be installed on the machine (it is a separate binary,
not a Python package):

```bash
# Ubuntu / Debian
sudo apt update
sudo apt install tesseract-ocr
# Optional extra language packs for Telugu / Hindi / Tamil OCR:
sudo apt install tesseract-ocr-tel tesseract-ocr-hin tesseract-ocr-tam
```

On Windows, install Tesseract from the UB-Mannheim build and add it to PATH.
On macOS: `brew install tesseract tesseract-lang`.

### 4.2 Python dependencies

```bash
cd edu_ocr_app
python -m venv venv
source venv/bin/activate        # venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### 4.3 (Optional) Configure an API key

```bash
cp .env.example .env
# then open .env and optionally set:
# ANTHROPIC_API_KEY=sk-ant-...
```

The app **works fully without any API key** — if `ANTHROPIC_API_KEY` is not
set, `ai_utils.py` automatically uses a built-in offline extractive
summarizer instead of calling an external AI API. No key is ever
hard-coded in the source code.

## 5. Execution Commands

```bash
python app.py
```

Then open **http://127.0.0.1:5000** in a browser.

Workflow in the UI:
1. Upload a JPG/JPEG/PNG/PDF and click **Run OCR**.
2. Review/edit the extracted text, then choose source/target language and
   click **Translate**.
3. Click **Explain / Summarize** to get a simple explanation, summary and
   important points.
4. Choose a speech language and click **Generate Audio** to listen.
5. Use the **Download** buttons to get the PDF, DOCX or MP3 output.

## 6. Notes on Design Decisions

- **Modularity:** every pipeline stage lives in its own file under `utils/`
  with a small, well-defined function-based interface, so any one module
  (e.g. the translation engine) can be swapped out without touching the
  others.
- **Fault tolerance:** every module raises its own specific exception type
  (`OCRError`, `TranslationError`, `AIExplanationError`, `TTSError`,
  `ExportError`). `app.py` catches these per-step and returns a clear JSON
  error message instead of letting one failing step crash the whole app.
- **No hard-coded secrets:** the optional Claude API key is read from the
  environment via `python-dotenv`; the app runs correctly with it unset.
- **Extensibility:** `LANG_MAP`, `LANGUAGE_CODES`, `LANGUAGE_NAMES` and
  `TTS_LANG_CODES` are simple dictionaries at the top of each module —
  add a new language everywhere by adding one entry (plus installing the
  matching Tesseract language pack for OCR).

## 7. Known Limitations (fair to mention in a project review)

- Session/result state is kept in an in-memory Python dictionary
  (`SESSIONS` in `app.py`), which is adequate for a local single-user demo
  but is not persistent across server restarts and is not designed for
  concurrent multi-user production traffic.
- Translation and text-to-speech require an internet connection (they call
  Google Translate / Google TTS endpoints). OCR itself works fully offline.
- OCR accuracy for Telugu/Hindi/Tamil depends on installing the matching
  Tesseract language packs and on image quality.
- The offline AI summarizer (used when no API key is set) is an extractive
  method (it selects/combines existing sentences) rather than a generative
  one; it is accurate and dependency-light but less fluent than an LLM.

See `TEST_CASES.md` for the test plan and results.
