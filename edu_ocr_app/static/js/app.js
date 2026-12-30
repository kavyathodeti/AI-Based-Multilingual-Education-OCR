// AI-Based Multilingual Education Through OCR - frontend logic
// Talks to the Flask backend endpoints: /upload /translate /explain /tts /download

let currentDocId = null;

function $(id) { return document.getElementById(id); }

function setStatus(elId, message, type) {
  const el = $(elId);
  el.textContent = message || "";
  el.className = "status" + (type ? " " + type : "");
}

function show(elId) { $(elId).hidden = false; }

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({ success: false, error: "Invalid server response." }));
  if (!res.ok || !data.success) {
    throw new Error(data.error || "Request failed.");
  }
  return data;
}

// ---------------------------------------------------------------------
// 1 & 2. Upload + OCR
// ---------------------------------------------------------------------
$("ocrBtn").addEventListener("click", async () => {
  const fileInput = $("fileInput");
  if (!fileInput.files.length) {
    setStatus("uploadStatus", "Please choose a JPG, JPEG, PNG or PDF file first.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  formData.append("ocr_language", $("ocrLanguage").value);

  setStatus("uploadStatus", "Running OCR... please wait.", "");
  $("ocrBtn").disabled = true;

  try {
    const res = await fetch("/upload", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok || !data.success) throw new Error(data.error || "Upload failed.");

    currentDocId = data.doc_id;
    $("ocrText").value = data.ocr_text;
    $("detectedLanguage").textContent = "Detected Language: " + data.detected_language;

    show("ocrResultCard");
    show("translateCard");
    show("explainCard");   // explanation can also run directly on OCR text
    show("ttsCard");
    show("downloadCard");

    setStatus("uploadStatus", "OCR completed successfully.", "success");
  } catch (err) {
    setStatus("uploadStatus", err.message, "error");
  } finally {
    $("ocrBtn").disabled = false;
  }
});

// ---------------------------------------------------------------------
// 3 & 4. Translation
// ---------------------------------------------------------------------
$("translateBtn").addEventListener("click", async () => {
  if (!currentDocId) {
    setStatus("translateStatus", "Please run OCR first.", "error");
    return;
  }
  setStatus("translateStatus", "Translating... please wait.", "");
  $("translateBtn").disabled = true;

  try {
    const data = await postJSON("/translate", {
      doc_id: currentDocId,
      source_language: $("sourceLang").value,
      target_language: $("targetLang").value,
      text: $("ocrText").value,
    });
    $("translatedText").value = data.translated_text;
    show("translateResultCard");
    setStatus("translateStatus", "Translation completed successfully.", "success");
  } catch (err) {
    setStatus("translateStatus", err.message, "error");
  } finally {
    $("translateBtn").disabled = false;
  }
});

// ---------------------------------------------------------------------
// 5. AI Explanation / Summary / Points
// ---------------------------------------------------------------------
$("explainBtn").addEventListener("click", async () => {
  if (!currentDocId) {
    setStatus("explainStatus", "Please run OCR first.", "error");
    return;
  }
  const text = $("translatedText").value || $("ocrText").value;
  setStatus("explainStatus", "Generating explanation and summary... please wait.", "");
  $("explainBtn").disabled = true;

  try {
    const data = await postJSON("/explain", { doc_id: currentDocId, text: text });
    $("explanationText").textContent = data.explanation;
    $("summaryText").textContent = data.summary;

    const list = $("pointsList");
    list.innerHTML = "";
    (data.points || []).forEach((pt) => {
      const li = document.createElement("li");
      li.textContent = pt;
      list.appendChild(li);
    });

    show("explainResultCard");
    setStatus("explainStatus", "Explanation generated successfully.", "success");
  } catch (err) {
    setStatus("explainStatus", err.message, "error");
  } finally {
    $("explainBtn").disabled = false;
  }
});

// ---------------------------------------------------------------------
// 6. Text-to-Speech
// ---------------------------------------------------------------------
$("ttsBtn").addEventListener("click", async () => {
  if (!currentDocId) {
    setStatus("ttsStatus", "Please run OCR first.", "error");
    return;
  }
  const text = $("explanationText").textContent || $("translatedText").value || $("ocrText").value;
  setStatus("ttsStatus", "Generating audio... please wait.", "");
  $("ttsBtn").disabled = true;

  try {
    const data = await postJSON("/tts", {
      doc_id: currentDocId,
      language: $("ttsLanguage").value,
      text: text,
    });
    const player = $("audioPlayer");
    player.src = data.audio_url;
    player.hidden = false;
    setStatus("ttsStatus", "Audio generated successfully.", "success");
  } catch (err) {
    setStatus("ttsStatus", err.message, "error");
  } finally {
    $("ttsBtn").disabled = false;
  }
});

// ---------------------------------------------------------------------
// 7. Downloads
// ---------------------------------------------------------------------
function download(filetype) {
  if (!currentDocId) {
    alert("Please run OCR first.");
    return;
  }
  window.location.href = `/download/${currentDocId}/${filetype}`;
}

$("downloadPdfBtn").addEventListener("click", () => download("pdf"));
$("downloadDocxBtn").addEventListener("click", () => download("docx"));
$("downloadMp3Btn").addEventListener("click", () => download("mp3"));
