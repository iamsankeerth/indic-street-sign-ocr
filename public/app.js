const LANGUAGES = [
  { code: "eng", label: "English" },
  { code: "ben", label: "Bengali" },
  { code: "guj", label: "Gujarati" },
  { code: "hin", label: "Hindi" },
  { code: "kan", label: "Kannada" },
  { code: "mal", label: "Malayalam" },
  { code: "ori", label: "Odia" },
  { code: "pan", label: "Punjabi" },
  { code: "tam", label: "Tamil" },
  { code: "tel", label: "Telugu" },
  { code: "mni", label: "Meitei" },
  { code: "sat", label: "Santali" }
];

const elements = {
  form: document.getElementById("transliteration-form"),
  fileInput: document.getElementById("image-file"),
  urlInput: document.getElementById("image-url"),
  sourceLang: document.getElementById("source-lang"),
  targetLang: document.getElementById("target-lang"),
  engine: document.getElementById("engine"),
  operation: document.getElementById("operation"),
  resetButton: document.getElementById("reset-button"),
  previewBox: document.getElementById("preview-box"),
  previewPlaceholder: document.getElementById("preview-placeholder"),
  previewImage: document.getElementById("preview-image"),
  serviceStatus: document.getElementById("service-status"),
  recognizedText: document.getElementById("recognized-text"),
  englishTransliteration: document.getElementById("english-transliteration"),
  targetTransliteration: document.getElementById("target-transliteration"),
  rawResponse: document.getElementById("raw-response")
};

const storageKeys = {
  sourceLang: "indic-source-lang",
  targetLang: "indic-target-lang",
  engine: "indic-engine",
  operation: "indic-operation"
};

let currentImageDataUrl = "";

function setBlockState(block, value, mode = "empty") {
  block.classList.remove("empty-state", "error-state", "success-state");
  block.classList.add(`${mode}-state`);
  block.textContent = value;
}

function prettyJson(value) {
  return JSON.stringify(value, null, 2);
}

function populateLanguageSelect(select, defaultCode) {
  select.innerHTML = "";
  for (const language of LANGUAGES) {
    const option = document.createElement("option");
    option.value = language.code;
    option.textContent = `${language.label} (${language.code})`;
    if (language.code === defaultCode) {
      option.selected = true;
    }
    select.appendChild(option);
  }
}

function loadPreferences() {
  const sourceLang = localStorage.getItem(storageKeys.sourceLang) || "pan";
  const targetLang = localStorage.getItem(storageKeys.targetLang) || "eng";
  const engine = localStorage.getItem(storageKeys.engine) || "tesseract";
  const operation = localStorage.getItem(storageKeys.operation) || "normal";

  populateLanguageSelect(elements.sourceLang, sourceLang);
  populateLanguageSelect(elements.targetLang, targetLang);
  elements.engine.value = engine;
  elements.operation.value = operation;
}

function savePreferences() {
  localStorage.setItem(storageKeys.sourceLang, elements.sourceLang.value);
  localStorage.setItem(storageKeys.targetLang, elements.targetLang.value);
  localStorage.setItem(storageKeys.engine, elements.engine.value);
  localStorage.setItem(storageKeys.operation, elements.operation.value);
}

function showPreview(source) {
  if (!source) {
    elements.previewImage.removeAttribute("src");
    elements.previewImage.style.display = "none";
    elements.previewPlaceholder.style.display = "block";
    return;
  }

  elements.previewImage.src = source;
  elements.previewImage.style.display = "block";
  elements.previewPlaceholder.style.display = "none";
}

function setStatus(message, className = "") {
  elements.serviceStatus.textContent = message;
  elements.serviceStatus.className = className;
}

function detectTargetText(response) {
  return (
    response?.tranliteratedTo ??
    response?.transliteratedTo ??
    response?.targetTransliteration ??
    response?.output ??
    ""
  );
}

async function fileToDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error || new Error("Could not read file"));
    reader.readAsDataURL(file);
  });
}

async function fetchHealth() {
  try {
    const response = await fetch("/api/health");
    const data = await response.json();
    if (response.ok && data.ok) {
      const backendName = data.backend || "OCR backend";
      const modelId = data.modelId ? ` (${data.modelId})` : "";
      setStatus(`${backendName} ready${modelId}`, "success-state");
      return;
    }

    if (data?.state === "loading" || data?.state === "starting") {
      const backendName = data.backend || "OCR backend";
      setStatus(`${backendName} is ${data.state}...`, "empty-state");
      return;
    }

    const backendName = data?.backend || "OCR backend";
    const detail = data?.error ? `: ${data.error}` : "";
    setStatus(`${backendName} unavailable${detail}`, "error-state");
  } catch (error) {
    setStatus(`Connection check failed: ${error.message}`, "error-state");
  }
}

async function runTransliteration(payload) {
  const response = await fetch("/api/transliterate", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  const rawText = await response.text();
  let parsed = null;

  try {
    parsed = rawText ? JSON.parse(rawText) : null;
  } catch {
    parsed = null;
  }

  if (!response.ok) {
    const message = parsed?.error || rawText || `Request failed with ${response.status}`;
    throw new Error(message);
  }

  return parsed ?? { raw: rawText };
}

elements.fileInput.addEventListener("change", async () => {
  const file = elements.fileInput.files?.[0];
  if (!file) {
    currentImageDataUrl = "";
    showPreview("");
    return;
  }

  currentImageDataUrl = await fileToDataUrl(file);
  showPreview(currentImageDataUrl);
  elements.urlInput.value = "";
});

elements.urlInput.addEventListener("input", () => {
  const value = elements.urlInput.value.trim();
  if (value) {
    showPreview(value);
    currentImageDataUrl = "";
  } else if (!elements.fileInput.files?.length) {
    showPreview("");
  }
});

elements.resetButton.addEventListener("click", () => {
  elements.form.reset();
  currentImageDataUrl = "";
  showPreview("");
  loadPreferences();
  setBlockState(elements.recognizedText, "Waiting for a run.");
  setBlockState(elements.englishTransliteration, "Waiting for a run.");
  setBlockState(elements.targetTransliteration, "Waiting for a run.");
  setBlockState(elements.rawResponse, "Waiting for a run.");
});

elements.form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const file = elements.fileInput.files?.[0];
  const imageUrl = elements.urlInput.value.trim();
  const imageSource = file ? currentImageDataUrl : imageUrl;

  if (!imageSource) {
    setBlockState(elements.rawResponse, "Please upload an image or paste an image URL.", "error");
    return;
  }

  savePreferences();
  setStatus("Running transliteration...", "empty-state");
  setBlockState(elements.rawResponse, "Waiting for service response...");

  try {
    const response = await runTransliteration({
      filePath: imageSource,
      sourcelang: elements.sourceLang.value,
      tolang: elements.targetLang.value,
      operation: elements.operation.value,
      engine: elements.engine.value
    });

    const recognizedText = response?.recognizedText || response?.text || "No recognized text returned.";
    const englishText = response?.englishTransliteration || "No English transliteration returned.";
    const targetText = detectTargetText(response) || "No target transliteration returned.";
    const backendLabel = response?.backend ? ` (${response.backend})` : "";

    setStatus(`Transliteration complete.${backendLabel}`, "success-state");
    setBlockState(elements.recognizedText, recognizedText);
    setBlockState(elements.englishTransliteration, englishText);
    setBlockState(elements.targetTransliteration, targetText);
    setBlockState(elements.rawResponse, prettyJson(response));
  } catch (error) {
    setStatus("Transliteration failed.", "error-state");
    setBlockState(elements.rawResponse, error.message, "error");
    setBlockState(elements.recognizedText, "No result because the request failed.");
    setBlockState(elements.englishTransliteration, "No result because the request failed.");
    setBlockState(elements.targetTransliteration, "No result because the request failed.");
  }
});

loadPreferences();
showPreview("");
setBlockState(elements.recognizedText, "Waiting for a run.");
setBlockState(elements.englishTransliteration, "Waiting for a run.");
setBlockState(elements.targetTransliteration, "Waiting for a run.");
setBlockState(elements.rawResponse, "Waiting for a run.");
fetchHealth();
