const fs = require("fs/promises");
const fsSync = require("fs");
const path = require("path");
const { spawn } = require("child_process");
const { createWorker } = require("tesseract.js");
const Sanscript = require("@indic-transliteration/sanscript");

const modelRootDir = path.join(__dirname, "tessdata");
const modelCacheDir = path.join(modelRootDir, ".cache");
const preprocessScriptPath = path.join(__dirname, "scripts", "preprocess-image.py");
const gotBackendScriptPath = path.join(__dirname, "scripts", "got_ocr_backend.py");
const paddleBackendScriptPath = path.join(__dirname, "scripts", "paddleocr_backend.py");
const gotBackendPort = Number(process.env.OCR_BACKEND_PORT || 5055);
const gotBackendUrl = `http://127.0.0.1:${gotBackendPort}`;
const paddleBackendPort = Number(process.env.PADDLEOCR_BACKEND_PORT || 5057);
const paddleBackendUrl = `http://127.0.0.1:${paddleBackendPort}`;
const ocrBackendMode = String(process.env.OCR_BACKEND || "got").trim().toLowerCase();
const fallbackMode = String(process.env.OCR_FALLBACK || "none").trim().toLowerCase();
const mockOcrEcho = process.env.MOCK_OCR_ECHO === "1";
const maxPreprocessDimension = Number(process.env.OCR_MAX_DIMENSION || 900);

const LANGUAGE_TO_SCRIPT = {
  ben: "bengali",
  guj: "gujarati",
  hin: "devanagari",
  kan: "kannada",
  mal: "malayalam",
  mni: "manipuri",
  ori: "oriya",
  pan: "gurmukhi",
  sat: "ol_chiki",
  tam: "tamil",
  tel: "telugu"
};

const workerCache = new Map();
const localModelPresence = new Map();
let gotBackendProcess = null;
let gotBackendReadyPromise = null;
let gotBackendStdout = "";
let gotBackendStderr = "";
let gotBackendStatus = {
  backend: "got-ocr",
  mode: ocrBackendMode,
  state: "idle",
  url: gotBackendUrl
};

let paddleBackendProcess = null;
let paddleBackendReadyPromise = null;
let paddleBackendStdout = "";
let paddleBackendStderr = "";
let paddleBackendStatus = {
  backend: "paddleocr-v5",
  mode: ocrBackendMode,
  state: "idle",
  url: paddleBackendUrl
};

function normalizeText(value) {
  return String(value || "")
    .replace(/\r\n/g, "\n")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function normalizeLang(code, fallback = "eng") {
  const value = String(code || "").trim().toLowerCase();
  return value || fallback;
}

function scriptForLang(code) {
  const lang = normalizeLang(code, "");
  if (lang === "eng") {
    return "itrans";
  }
  return LANGUAGE_TO_SCRIPT[lang] || null;
}

function transliterate(text, fromScheme, toScheme) {
  if (!text || !fromScheme || !toScheme || fromScheme === toScheme) {
    return text;
  }

  try {
    return Sanscript.t(text, fromScheme, toScheme);
  } catch {
    return text;
  }
}

async function getWorker(lang) {
  const normalizedLang = normalizeLang(lang);
  const hasLocalModel = await hasIndicModel(normalizedLang);
  const cacheKey = `${hasLocalModel ? "local" : "default"}:${normalizedLang}`;

  if (!workerCache.has(cacheKey)) {
    const workerPromise = (async () => {
      const workerOptions = hasLocalModel
        ? {
            cachePath: modelCacheDir,
            gzip: false,
            langPath: modelRootDir
          }
        : {};
      if (hasLocalModel) {
        await fs.mkdir(modelCacheDir, { recursive: true });
      }
      const worker = await createWorker(normalizedLang, 1, workerOptions);
      return worker;
    })().catch((error) => {
      workerCache.delete(cacheKey);
      throw error;
    });

    workerCache.set(cacheKey, workerPromise);
  }

  return workerCache.get(cacheKey);
}

async function hasIndicModel(lang) {
  const normalizedLang = normalizeLang(lang);
  if (normalizedLang === "eng") {
    return false;
  }

  if (localModelPresence.has(normalizedLang)) {
    return localModelPresence.get(normalizedLang);
  }

  const modelPath = path.join(modelRootDir, `${normalizedLang}.traineddata`);
  const exists = await fs
    .access(modelPath)
    .then(() => true)
    .catch(() => false);
  localModelPresence.set(normalizedLang, exists);
  return exists;
}

async function recognizeWithFallback(image, sourceLang) {
  const primaryLang = normalizeLang(sourceLang);
  const candidates = primaryLang === "eng" ? ["eng"] : [primaryLang, "eng"];
  let lastError = null;

  for (const candidate of candidates) {
    try {
      const worker = await getWorker(candidate);
      const result = await worker.recognize(image);
      return { lang: candidate, result };
    } catch (error) {
      lastError = error;
    }
  }

  throw lastError || new Error("OCR failed");
}

async function readImageSource(filePath) {
  const value = String(filePath || "").trim();

  if (!value) {
    throw new Error("filePath is required");
  }

  if (/^data:/i.test(value)) {
    return value;
  }

  if (/^https?:\/\//i.test(value)) {
    const response = await fetch(value);
    if (!response.ok) {
      throw new Error(`Failed to fetch source image: HTTP ${response.status}`);
    }

    const contentType = response.headers.get("content-type") || "application/octet-stream";
    const bytes = Buffer.from(await response.arrayBuffer());
    return `data:${contentType};base64,${bytes.toString("base64")}`;
  }

  const resolvedPath = path.isAbsolute(value) ? value : path.resolve(process.cwd(), value);
  const bytes = await fs.readFile(resolvedPath);
  const ext = path.extname(resolvedPath).toLowerCase();
  const contentType =
    ext === ".png" ? "image/png" :
    ext === ".jpg" || ext === ".jpeg" ? "image/jpeg" :
    ext === ".webp" ? "image/webp" :
    "application/octet-stream";

  return `data:${contentType};base64,${bytes.toString("base64")}`;
}

function selectPythonBinary() {
  const fallbackCandidate = path.join(
    __dirname,
    "..",
    "best-take",
    "qwen_edit_service",
    ".venv",
    "Scripts",
    "python.exe"
  );

  const candidates = [
    process.env.OCR_PYTHON_BIN,
    fallbackCandidate,
    "python"
  ].filter(Boolean);

  for (const candidate of candidates) {
    if (candidate === "python" || fsSync.existsSync(candidate)) {
      return candidate;
    }
  }

  return "python";
}

function ensureGotBackendStarted() {
  if (mockOcrEcho) {
    return Promise.resolve(null);
  }

  if (ocrBackendMode === "tesseract") {
    return Promise.resolve(null);
  }

  if (gotBackendProcess && gotBackendProcess.exitCode === null) {
    return Promise.resolve(gotBackendProcess);
  }

  if (gotBackendReadyPromise) {
    return gotBackendReadyPromise;
  }

  gotBackendStatus = {
    backend: "got-ocr",
    mode: ocrBackendMode,
    state: "starting",
    url: gotBackendUrl
  };

  gotBackendReadyPromise = new Promise((resolve, reject) => {
    const pythonBinary = selectPythonBinary();
    const child = spawn(pythonBinary, [gotBackendScriptPath, "--port", String(gotBackendPort)], {
      cwd: __dirname,
      env: {
        ...process.env,
        OCR_BACKEND_PORT: String(gotBackendPort),
        OCR_MODEL_ID: process.env.OCR_MODEL_ID || "stepfun-ai/GOT-OCR-2.0-hf",
        OCR_MAX_NEW_TOKENS: process.env.OCR_MAX_NEW_TOKENS || "1024",
        OCR_MAX_IMAGE_SIDE: process.env.OCR_MAX_IMAGE_SIDE || "1024"
      },
      stdio: ["ignore", "pipe", "pipe"]
    });

    gotBackendProcess = child;
    gotBackendStdout = "";
    gotBackendStderr = "";

    child.stdout.on("data", (chunk) => {
      gotBackendStdout += chunk.toString("utf8");
    });

    child.stderr.on("data", (chunk) => {
      gotBackendStderr += chunk.toString("utf8");
    });

    child.on("error", (error) => {
      gotBackendStatus = {
        backend: "got-ocr",
        mode: ocrBackendMode,
        state: "error",
        url: gotBackendUrl,
        error: error.message
      };
      gotBackendReadyPromise = null;
      reject(error);
    });

    child.on("exit", (code, signal) => {
      if (code !== 0) {
        gotBackendStatus = {
          backend: "got-ocr",
          mode: ocrBackendMode,
          state: "error",
          url: gotBackendUrl,
          error: gotBackendStderr.trim() || `GOT backend exited with code ${code}${signal ? ` signal ${signal}` : ""}`
        };
      } else if (gotBackendStatus.state !== "ready") {
        gotBackendStatus = {
          backend: "got-ocr",
          mode: ocrBackendMode,
          state: "stopped",
          url: gotBackendUrl
        };
      }
      gotBackendReadyPromise = null;
      gotBackendProcess = null;
    });

    const started = Date.now();
    const deadline = started + Number(process.env.OCR_BACKEND_STARTUP_TIMEOUT_MS || 1800000);

    const poll = async () => {
      while (Date.now() < deadline) {
        try {
          const response = await fetch(`${gotBackendUrl}/health`);
          const json = await response.json();
          gotBackendStatus = {
            backend: "got-ocr",
            mode: ocrBackendMode,
            state: json.status || (json.ok ? "ready" : "loading"),
            url: gotBackendUrl,
            modelId: json.model_id || json.modelId || process.env.OCR_MODEL_ID || "stepfun-ai/GOT-OCR-2.0-hf",
            device: json.device,
            error: json.error || null
          };
          if (json.ok) {
            resolve(child);
            return;
          }
          if (json.status === "error") {
            reject(new Error(json.error || "GOT OCR backend failed to load"));
            return;
          }
        } catch (error) {
          gotBackendStatus = {
            backend: "got-ocr",
            mode: ocrBackendMode,
            state: "starting",
            url: gotBackendUrl,
            error: error.message
          };
        }
        await new Promise((resolveDelay) => setTimeout(resolveDelay, 1000));
      }
      reject(new Error(`Timed out waiting for GOT OCR backend after ${Date.now() - started}ms`));
    };

    void poll();
  });

  return gotBackendReadyPromise;
}

async function getGotBackendHealth() {
  if (ocrBackendMode === "tesseract") {
    return {
      ok: false,
      backend: "got-ocr",
      mode: ocrBackendMode,
      state: "disabled",
      url: gotBackendUrl,
      ocrServiceUrl: gotBackendUrl,
      modelId: null,
      model_id: null,
      device: null,
      error: null
    };
  }

  try {
    const response = await fetch(`${gotBackendUrl}/health`);
    const json = await response.json();
    gotBackendStatus = {
      backend: "got-ocr",
      mode: ocrBackendMode,
      state: json.status || (json.ok ? "ready" : "loading"),
      url: gotBackendUrl,
      ocrServiceUrl: gotBackendUrl,
      modelId: json.model_id || json.modelId || process.env.OCR_MODEL_ID || "stepfun-ai/GOT-OCR-2.0-hf",
      model_id: json.model_id || json.modelId || process.env.OCR_MODEL_ID || "stepfun-ai/GOT-OCR-2.0-hf",
      device: json.device,
      error: json.error || null
    };
    return {
      ok: Boolean(json.ok),
      backend: "got-ocr",
      mode: ocrBackendMode,
      state: json.status || (json.ok ? "ready" : "loading"),
      url: gotBackendUrl,
      ocrServiceUrl: gotBackendUrl,
      modelId: gotBackendStatus.modelId,
      model_id: gotBackendStatus.model_id,
      device: json.device || null,
      error: json.error || null,
      startedAt: json.started_at || null,
      readyAt: json.ready_at || null
    };
  } catch (error) {
    return {
      ok: false,
      backend: "got-ocr",
      mode: ocrBackendMode,
      state: gotBackendStatus.state || "starting",
      url: gotBackendUrl,
      ocrServiceUrl: gotBackendUrl,
      modelId: gotBackendStatus.modelId || null,
      model_id: gotBackendStatus.model_id || null,
      device: gotBackendStatus.device || null,
      error: error.message
    };
  }
}

async function recognizeWithGotBackend(imageSource, { sourceLang, targetLang, operation }) {
  await ensureGotBackendStarted();

  const deadline = Date.now() + Number(process.env.OCR_BACKEND_REQUEST_TIMEOUT_MS || 900000);
  while (Date.now() < deadline) {
    const health = await getGotBackendHealth();
    if (health.ok) {
      break;
    }
    if (health.state === "error") {
      throw new Error(health.error || "GOT OCR backend failed");
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }

  const response = await fetch(`${gotBackendUrl}/recognize`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      imageDataUrl: imageSource,
      sourceLang,
      targetLang,
      operation
    })
  });

  const text = await response.text();
  let json = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    json = null;
  }

  if (!response.ok) {
    const error = json?.error || text || `HTTP ${response.status}`;
    throw new Error(error);
  }

  return json;
}

// PaddleOCR Backend Functions
function ensurePaddleBackendStarted() {
  if (mockOcrEcho) {
    return Promise.resolve(null);
  }

  if (ocrBackendMode !== "paddle") {
    return Promise.resolve(null);
  }

  if (paddleBackendProcess && paddleBackendProcess.exitCode === null) {
    return Promise.resolve(paddleBackendProcess);
  }

  if (paddleBackendReadyPromise) {
    return paddleBackendReadyPromise;
  }

  paddleBackendStatus = {
    backend: "paddleocr-v5",
    mode: ocrBackendMode,
    state: "starting",
    url: paddleBackendUrl
  };

  paddleBackendReadyPromise = new Promise((resolve, reject) => {
    const pythonBinary = selectPythonBinary();
    const child = spawn(pythonBinary, [paddleBackendScriptPath, "--port", String(paddleBackendPort)], {
      cwd: __dirname,
      env: {
        ...process.env,
        PADDLEOCR_BACKEND_PORT: String(paddleBackendPort),
        PADDLEOCR_USE_GPU: process.env.PADDLEOCR_USE_GPU || "true"
      },
      stdio: ["ignore", "pipe", "pipe"]
    });

    paddleBackendProcess = child;
    paddleBackendStdout = "";
    paddleBackendStderr = "";

    child.stdout.on("data", (chunk) => {
      paddleBackendStdout += chunk.toString("utf8");
    });

    child.stderr.on("data", (chunk) => {
      paddleBackendStderr += chunk.toString("utf8");
    });

    child.on("error", (error) => {
      paddleBackendStatus = {
        backend: "paddleocr-v5",
        mode: ocrBackendMode,
        state: "error",
        url: paddleBackendUrl,
        error: error.message
      };
      paddleBackendReadyPromise = null;
      reject(error);
    });

    child.on("exit", (code, signal) => {
      if (code !== 0) {
        paddleBackendStatus = {
          backend: "paddleocr-v5",
          mode: ocrBackendMode,
          state: "error",
          url: paddleBackendUrl,
          error: paddleBackendStderr.trim() || `PaddleOCR backend exited with code ${code}${signal ? ` signal ${signal}` : ""}`
        };
      } else if (paddleBackendStatus.state !== "ready") {
        paddleBackendStatus = {
          backend: "paddleocr-v5",
          mode: ocrBackendMode,
          state: "stopped",
          url: paddleBackendUrl
        };
      }
      paddleBackendReadyPromise = null;
      paddleBackendProcess = null;
    });

    const started = Date.now();
    const deadline = started + Number(process.env.OCR_BACKEND_STARTUP_TIMEOUT_MS || 180000);

    const poll = async () => {
      while (Date.now() < deadline) {
        try {
          const response = await fetch(`${paddleBackendUrl}/health`);
          const json = await response.json();
          paddleBackendStatus = {
            backend: "paddleocr-v5",
            mode: ocrBackendMode,
            state: json.status || (json.ok ? "ready" : "loading"),
            url: paddleBackendUrl,
            device: json.device,
            error: json.error || null
          };
          if (json.ok) {
            resolve(child);
            return;
          }
          if (json.status === "error") {
            reject(new Error(json.error || "PaddleOCR backend failed to load"));
            return;
          }
        } catch (error) {
          paddleBackendStatus = {
            backend: "paddleocr-v5",
            mode: ocrBackendMode,
            state: "starting",
            url: paddleBackendUrl,
            error: error.message
          };
        }
        await new Promise((resolveDelay) => setTimeout(resolveDelay, 1000));
      }
      reject(new Error(`Timed out waiting for PaddleOCR backend after ${Date.now() - started}ms`));
    };

    void poll();
  });

  return paddleBackendReadyPromise;
}

async function getPaddleBackendHealth() {
  if (ocrBackendMode !== "paddle") {
    return {
      ok: false,
      backend: "paddleocr-v5",
      mode: ocrBackendMode,
      state: "disabled",
      url: paddleBackendUrl,
      ocrServiceUrl: paddleBackendUrl,
      device: null,
      error: null
    };
  }

  try {
    const response = await fetch(`${paddleBackendUrl}/health`);
    const json = await response.json();
    paddleBackendStatus = {
      backend: "paddleocr-v5",
      mode: ocrBackendMode,
      state: json.status || (json.ok ? "ready" : "loading"),
      url: paddleBackendUrl,
      ocrServiceUrl: paddleBackendUrl,
      device: json.device,
      error: json.error || null
    };
    return {
      ok: Boolean(json.ok),
      backend: "paddleocr-v5",
      mode: ocrBackendMode,
      state: json.status || (json.ok ? "ready" : "loading"),
      url: paddleBackendUrl,
      ocrServiceUrl: paddleBackendUrl,
      device: json.device || null,
      error: json.error || null,
      startedAt: json.started_at || null,
      readyAt: json.ready_at || null
    };
  } catch (error) {
    return {
      ok: false,
      backend: "paddleocr-v5",
      mode: ocrBackendMode,
      state: paddleBackendStatus.state || "starting",
      url: paddleBackendUrl,
      ocrServiceUrl: paddleBackendUrl,
      device: paddleBackendStatus.device || null,
      error: error.message
    };
  }
}

async function recognizeWithPaddleBackend(imageSource, { sourceLang, targetLang, operation }) {
  await ensurePaddleBackendStarted();

  const deadline = Date.now() + Number(process.env.OCR_BACKEND_REQUEST_TIMEOUT_MS || 900000);
  while (Date.now() < deadline) {
    const health = await getPaddleBackendHealth();
    if (health.ok) {
      break;
    }
    if (health.state === "error") {
      throw new Error(health.error || "PaddleOCR backend failed");
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }

  const response = await fetch(`${paddleBackendUrl}/recognize`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      imageDataUrl: imageSource,
      sourceLang,
      targetLang,
      operation
    })
  });

  const text = await response.text();
  let json = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    json = null;
  }

  if (!response.ok) {
    const error = json?.error || text || `HTTP ${response.status}`;
    throw new Error(error);
  }

  return json;
}

function runPythonPreprocessor(payload) {
  return new Promise((resolve, reject) => {
    const child = spawn("python", [preprocessScriptPath], {
      stdio: ["pipe", "pipe", "pipe"]
    });

    let stdout = "";
    let stderr = "";

    child.stdout.on("data", (chunk) => {
      stdout += chunk.toString("utf8");
    });

    child.stderr.on("data", (chunk) => {
      stderr += chunk.toString("utf8");
    });

    child.on("error", reject);

    child.on("close", (code) => {
      if (code !== 0) {
        reject(new Error(stderr.trim() || `Preprocessor exited with code ${code}`));
        return;
      }
      resolve(stdout);
    });

    child.stdin.end(payload);
  });
}

async function preprocessImageForOcr(imageSource, operation = "normal") {
  const value = String(imageSource || "").trim();
  if (!value) {
    throw new Error("filePath is required");
  }

  const normalizedOperation = String(operation || "normal").trim().toLowerCase();
  if (normalizedOperation === "normal") {
    return value;
  }

  const payload = JSON.stringify({
    imageDataUrl: value,
    maxDimension: maxPreprocessDimension,
    operation: normalizedOperation
  });

  try {
    const stdout = await runPythonPreprocessor(payload);
    const parsed = stdout ? JSON.parse(stdout) : null;
    if (parsed && typeof parsed.dataUrl === "string" && parsed.dataUrl.startsWith("data:")) {
      return parsed.dataUrl;
    }
  } catch (error) {
    if (process.env.OCR_PREPROCESS_STRICT === "1") {
      throw new Error(`Image preprocessing failed: ${error.message}`);
    }
  }

  return value;
}

function composeTransliterationResult({ recognizedText, sourceLang, targetLang, operation, sourceScheme, backend, confidence, ocrLanguage, extra = {} }) {
  const normalizedSourceLang = normalizeLang(sourceLang);
  const normalizedTargetLang = normalizeLang(targetLang);
  const sourceSchemeName = sourceScheme || scriptForLang(normalizedSourceLang) || "itrans";
  const targetScheme = scriptForLang(normalizedTargetLang);
  const normalizedText = normalizeText(recognizedText);
  const englishTransliteration = sourceSchemeName
    ? transliterate(normalizedText, sourceSchemeName, "itrans")
    : normalizedText;
  const targetTransliteration = sourceSchemeName && targetScheme
    ? transliterate(normalizedText, sourceSchemeName, targetScheme)
    : normalizedText;

  return {
    backend,
    confidence: confidence ?? null,
    englishTransliteration,
    recognizedText: normalizedText,
    sourceLang: normalizedSourceLang,
    targetLang: normalizedTargetLang,
    operation: String(operation || "normal"),
    ocrLanguage: ocrLanguage || normalizedSourceLang,
    tranliteratedTo: targetTransliteration,
    transliteratedTo: targetTransliteration,
    ...extra
  };
}

async function localTransliterateImage(image, { sourceLang, targetLang, operation }) {
  const sourceImage = await readImageSource(image);

  // Try PaddleOCR backend if configured
  if (ocrBackendMode === "paddle") {
    try {
      const paddleResult = await recognizeWithPaddleBackend(sourceImage, { sourceLang, targetLang, operation });
      const sourceScheme = scriptForLang(sourceLang);
      return composeTransliterationResult({
        recognizedText: paddleResult.recognizedText || "",
        sourceLang,
        targetLang,
        operation,
        sourceScheme,
        backend: paddleResult.backend || "paddleocr-v5",
        confidence: paddleResult.confidence ?? null,
        ocrLanguage: paddleResult.sourceLang || sourceLang,
        extra: {
          modelId: paddleResult.modelId,
          device: paddleResult.device,
          detections: paddleResult.detections
        }
      });
    } catch (error) {
      if (fallbackMode === "none") {
        throw error;
      }
      // Fall through to next backend
    }
  }

  // Try GOT OCR backend if configured (and not tesseract mode)
  if (ocrBackendMode !== "tesseract" && ocrBackendMode !== "paddle") {
    try {
      const gotResult = await recognizeWithGotBackend(sourceImage, { sourceLang, targetLang, operation });
      const sourceScheme = scriptForLang(sourceLang);
      return composeTransliterationResult({
        recognizedText: gotResult.recognizedText || "",
        sourceLang,
        targetLang,
        operation,
        sourceScheme,
        backend: gotResult.backend || "got-ocr",
        confidence: gotResult.confidence ?? null,
        ocrLanguage: gotResult.sourceLang || sourceLang,
        extra: {
          modelId: gotResult.modelId,
          device: gotResult.device,
          inputMimeType: gotResult.inputMimeType
        }
      });
    } catch (error) {
      if (fallbackMode !== "tesseract") {
        throw error;
      }
    }
  }

  // Fallback to Tesseract
  const imageForOcr = await preprocessImageForOcr(sourceImage, operation);
  const { lang, result } = await recognizeWithFallback(imageForOcr, sourceLang);
  return composeTransliterationResult({
    recognizedText: result.data?.text || "",
    sourceLang,
    targetLang,
    operation,
    sourceScheme: scriptForLang(lang) || scriptForLang(sourceLang),
    backend: "local-tesseract",
    confidence: result.data?.confidence ?? null,
    ocrLanguage: lang
  });
}

async function shutdownWorkers() {
  const workers = await Promise.allSettled(workerCache.values());
  const liveWorkers = workers
    .filter((entry) => entry.status === "fulfilled" && entry.value && typeof entry.value.terminate === "function")
    .map((entry) => entry.value.terminate());
  await Promise.allSettled(liveWorkers);
}

async function getBackendStatus() {
  if (mockOcrEcho) {
    return {
      ok: true,
      backend: "mock",
      mode: "mock",
      state: "ready",
      url: null,
      ocrServiceUrl: null
    };
  }

  if (ocrBackendMode === "paddle") {
    return getPaddleBackendHealth();
  }

  return getGotBackendHealth();
}

if (ocrBackendMode === "paddle" && !mockOcrEcho) {
  void ensurePaddleBackendStarted();
} else if (ocrBackendMode !== "tesseract" && !mockOcrEcho) {
  void ensureGotBackendStarted();
}

process.once("exit", () => {
  if (gotBackendProcess && gotBackendProcess.exitCode === null) {
    try {
      gotBackendProcess.kill();
    } catch {
      // ignore shutdown errors
    }
  }
  if (paddleBackendProcess && paddleBackendProcess.exitCode === null) {
    try {
      paddleBackendProcess.kill();
    } catch {
      // ignore shutdown errors
    }
  }
  void shutdownWorkers();
});

module.exports = {
  getBackendStatus,
  ensureGotBackendStarted,
  ensurePaddleBackendStarted,
  getPaddleBackendHealth,
  localTransliterateImage,
  preprocessImageForOcr,
  readImageSource,
  shutdownWorkers
};
