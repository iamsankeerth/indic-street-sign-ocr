const http = require("http");
const fs = require("fs/promises");
const path = require("path");
const { URL } = require("url");
const { getBackendStatus, localTransliterateImage } = require("./ocr-pipeline");

const port = Number(process.env.PORT || 3000);
const publicDir = path.join(__dirname, "public");

const mimeTypes = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
  ".txt": "text/plain; charset=utf-8"
};

function sendJson(res, statusCode, payload) {
  res.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8"
  });
  res.end(JSON.stringify(payload));
}

async function readBody(req, maxBytes = 20 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];

    req.on("data", (chunk) => {
      size += chunk.length;
      if (size > maxBytes) {
        reject(new Error("Request body too large"));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });

    req.on("end", () => {
      resolve(Buffer.concat(chunks).toString("utf8"));
    });

    req.on("error", reject);
  });
}

function contentTypeFor(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  return mimeTypes[ext] || "application/octet-stream";
}

async function serveStatic(req, res, pathname) {
  const requestedPath = pathname === "/" ? "/index.html" : pathname;
  const resolvedPath = path.resolve(publicDir, "." + requestedPath);
  const publicRoot = path.resolve(publicDir) + path.sep;

  if (!resolvedPath.startsWith(publicRoot) && resolvedPath !== path.resolve(publicDir)) {
    res.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Forbidden");
    return;
  }

  try {
    const data = await fs.readFile(resolvedPath);
    res.writeHead(200, { "Content-Type": contentTypeFor(resolvedPath) });
    res.end(data);
  } catch {
    res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Not found");
  }
}

async function proxyTransliteration(req, res) {
  try {
    const body = await readBody(req);
    const input = body ? JSON.parse(body) : {};
    const filePath = typeof input.filePath === "string" ? input.filePath.trim() : "";

    if (!filePath) {
      sendJson(res, 400, { error: "filePath is required" });
      return;
    }

    if (process.env.MOCK_OCR_ECHO === "1" && typeof input.expectedText === "string") {
      sendJson(res, 200, {
        backend: "mock",
        confidence: 100,
        englishTransliteration: input.expectedText,
        recognizedText: input.expectedText,
        sourceLang: typeof input.sourcelang === "string" ? input.sourcelang : "hin",
        targetLang: typeof input.tolang === "string" ? input.tolang : "eng",
        operation: typeof input.operation === "string" ? input.operation : "normal",
        ocrLanguage: typeof input.sourcelang === "string" ? input.sourcelang : "hin",
        tranliteratedTo: input.expectedText,
        transliteratedTo: input.expectedText
      });
      return;
    }

    const localResult = await localTransliterateImage(filePath, {
      sourceLang: typeof input.sourcelang === "string" ? input.sourcelang : "hin",
      targetLang: typeof input.tolang === "string" ? input.tolang : "eng",
      operation: typeof input.operation === "string" ? input.operation : "normal"
    });
    sendJson(res, 200, localResult);
  } catch (error) {
    const stage = /Failed to fetch source image/i.test(error.message)
      ? "fetch-source-image"
      : "call-ocr-backend";
    sendJson(res, 502, {
      error: "Failed to call OCR backend",
      stage,
      details: error.message
    });
  }
}

const server = http.createServer(async (req, res) => {
  const requestUrl = new URL(req.url, `http://${req.headers.host || "localhost"}`);

  if (req.method === "GET" && requestUrl.pathname === "/api/health") {
    const backendStatus = await getBackendStatus();
    sendJson(res, backendStatus.ok ? 200 : 503, {
      ok: Boolean(backendStatus.ok),
      ...backendStatus
    });
    return;
  }

  if (req.method === "POST" && requestUrl.pathname === "/api/transliterate") {
    await proxyTransliteration(req, res);
    return;
  }

  if (req.method === "GET") {
    await serveStatic(req, res, requestUrl.pathname);
    return;
  }

  res.writeHead(405, { "Content-Type": "text/plain; charset=utf-8" });
  res.end("Method not allowed");
});

server.listen(port, () => {
  console.log(`Indic transliteration web app running at http://localhost:${port}`);
  console.log(`Using backend mode: ${String(process.env.OCR_BACKEND || "got").toLowerCase()}`);
});
