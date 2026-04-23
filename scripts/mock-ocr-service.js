const http = require("http");

const port = Number(process.env.PORT || 4123);

function sendJson(res, statusCode, payload) {
  res.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8"
  });
  res.end(JSON.stringify(payload));
}

function readBody(req, maxBytes = 10 * 1024 * 1024) {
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

const server = http.createServer(async (req, res) => {
  if (req.method === "GET" && req.url === "/health") {
    sendJson(res, 200, { ok: true });
    return;
  }

  if (req.method !== "POST" || req.url !== "/indiastring") {
    res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Not found");
    return;
  }

  try {
    const body = await readBody(req);
    const input = body ? JSON.parse(body) : {};
    const filePath = typeof input.filePath === "string" ? input.filePath : "";
    const recognizedText = typeof input.expectedText === "string" ? input.expectedText : "mock-recognized-text";

    sendJson(res, 200, {
      recognizedText,
      englishTransliteration: recognizedText,
      tranliteratedTo: typeof input.tolang === "string" ? `${recognizedText} (${input.tolang})` : recognizedText,
      inputKind: filePath.startsWith("data:") ? "data-url" : "url",
      receivedSourceLang: input.sourcelang,
      receivedTargetLang: input.tolang,
      receivedOperation: input.operation,
      receivedEngine: input.engine
    });
  } catch (error) {
    sendJson(res, 400, {
      error: "Invalid mock OCR request",
      details: error.message
    });
  }
});

server.listen(port, () => {
  console.log(`Mock OCR service listening on http://127.0.0.1:${port}`);
});
