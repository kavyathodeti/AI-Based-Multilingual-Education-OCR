document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("uploadForm");
  const submitBtn = document.getElementById("submitBtn");
  const loadingBox = document.getElementById("loadingBox");
  const errorBox = document.getElementById("errorBox");
  const resultsBox = document.getElementById("resultsBox");

  const detectedLang = document.getElementById("detectedLang");
  const originalText = document.getElementById("originalText");
  const translatedText = document.getElementById("translatedText");
  const explanationText = document.getElementById("explanationText");

  const audioPlayer = document.getElementById("audioPlayer");
  const playBtn = document.getElementById("playBtn");
  const pauseBtn = document.getElementById("pauseBtn");
  const stopBtn = document.getElementById("stopBtn");
  const downloadAudioBtn = document.getElementById("downloadAudioBtn");
  const downloadPdfBtn = document.getElementById("downloadPdfBtn");
  const downloadDocxBtn = document.getElementById("downloadDocxBtn");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    errorBox.classList.add("d-none");
    resultsBox.classList.add("d-none");
    loadingBox.classList.remove("d-none");
    submitBtn.disabled = true;

    const formData = new FormData(form);

    try {
      const response = await fetch("/api/process", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Something went wrong while processing the document.");
      }

      detectedLang.textContent = data.detected_language;
      originalText.textContent = data.original_text;
      translatedText.textContent = data.translated_text;
      explanationText.textContent = data.explanation || "No explanation generated.";

      if (data.audio_url) {
        audioPlayer.src = data.audio_url;
        downloadAudioBtn.href = `/api/download/audio/${data.job_id}`;
        downloadAudioBtn.classList.remove("disabled");
      } else {
        audioPlayer.removeAttribute("src");
        downloadAudioBtn.classList.add("disabled");
      }

      downloadPdfBtn.href = `/api/download/pdf/${data.job_id}`;
      downloadDocxBtn.href = `/api/download/docx/${data.job_id}`;

      resultsBox.classList.remove("d-none");
    } catch (err) {
      errorBox.textContent = err.message;
      errorBox.classList.remove("d-none");
    } finally {
      loadingBox.classList.add("d-none");
      submitBtn.disabled = false;
    }
  });

  playBtn.addEventListener("click", () => audioPlayer.play());
  pauseBtn.addEventListener("click", () => audioPlayer.pause());
  stopBtn.addEventListener("click", () => {
    audioPlayer.pause();
    audioPlayer.currentTime = 0;
  });
});
