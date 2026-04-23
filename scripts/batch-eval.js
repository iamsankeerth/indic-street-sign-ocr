const { spawn } = require("child_process");
const fs = require("fs/promises");
const path = require("path");

const port = 3001;
const serverUrl = `http://127.0.0.1:${port}`;
const repoRoot = path.join(__dirname, "..");
const datasetImagesDir = path.join(repoRoot, "..", "indian-scene-text-dataset", "Images");
const reportPath = path.join(repoRoot, "batch-eval-report.md");
const mockMode = process.argv.includes("--mock") || process.env.MOCK_OCR === "1";

function localImage(name) {
  return path.join(datasetImagesDir, name);
}

const cases = [
  {
    name: "Malayalam word 1",
    sourceLang: "mal",
    expected: "അകവൂർ",
    url: localImage("അകവൂർ_22_2655_0.jpg"),
    operation: "normal"
  },
  {
    name: "Malayalam word 1 invert",
    sourceLang: "mal",
    expected: "അകവൂർ",
    url: localImage("അകവൂർ_22_2655_0.jpg"),
    operation: "invert"
  },
  {
    name: "Malayalam word 1 binarize",
    sourceLang: "mal",
    expected: "അകവൂർ",
    url: localImage("അകവൂർ_22_2655_0.jpg"),
    operation: "binarize"
  },
  {
    name: "Telugu word 1",
    sourceLang: "tel",
    expected: "అజయ్",
    url: localImage("అజయ్_25_2491_2.jpg"),
    operation: "normal"
  },
  {
    name: "Telugu word 1 invert",
    sourceLang: "tel",
    expected: "అజయ్",
    url: localImage("అజయ్_25_2491_2.jpg"),
    operation: "invert"
  },
  {
    name: "Telugu word 1 binarize",
    sourceLang: "tel",
    expected: "అజయ్",
    url: localImage("అజయ్_25_2491_2.jpg"),
    operation: "binarize"
  },
  {
    name: "Tamil word 1",
    sourceLang: "tam",
    expected: "அகரம்",
    url: localImage("அகரம்_30_670_0.jpg"),
    operation: "normal"
  },
  {
    name: "Tamil word 1 invert",
    sourceLang: "tam",
    expected: "அகரம்",
    url: localImage("அகரம்_30_670_0.jpg"),
    operation: "invert"
  },
  {
    name: "Tamil word 1 binarize",
    sourceLang: "tam",
    expected: "அகரம்",
    url: localImage("அகரம்_30_670_0.jpg"),
    operation: "binarize"
  },
  {
    name: "Punjabi word 1",
    sourceLang: "pan",
    expected: "ਉਸਦੇ",
    url: localImage("ਉਸਦੇ_30_3782_1.jpg"),
    operation: "normal"
  },
  {
    name: "Punjabi word 1 invert",
    sourceLang: "pan",
    expected: "ਉਸਦੇ",
    url: localImage("ਉਸਦੇ_30_3782_1.jpg"),
    operation: "invert"
  },
  {
    name: "Punjabi word 1 binarize",
    sourceLang: "pan",
    expected: "ਉਸਦੇ",
    url: localImage("ਉਸਦੇ_30_3782_1.jpg"),
    operation: "binarize"
  },
  {
    name: "Hindi word 1",
    sourceLang: "hin",
    expected: "अगर",
    url: localImage("अगर_25_308_0.jpg"),
    operation: "normal"
  },
  {
    name: "Hindi word 1 invert",
    sourceLang: "hin",
    expected: "अगर",
    url: localImage("अगर_25_308_0.jpg"),
    operation: "invert"
  },
  {
    name: "Hindi word 1 binarize",
    sourceLang: "hin",
    expected: "अगर",
    url: localImage("अगर_25_308_0.jpg"),
    operation: "binarize"
  },
  {
    name: "English word 1",
    sourceLang: "eng",
    expected: "bombs",
    url: localImage("bombs_145_8619.jpg"),
    operation: "normal"
  },
  {
    name: "English word 1 invert",
    sourceLang: "eng",
    expected: "bombs",
    url: localImage("bombs_145_8619.jpg"),
    operation: "invert"
  },
  {
    name: "English word 1 binarize",
    sourceLang: "eng",
    expected: "bombs",
    url: localImage("bombs_145_8619.jpg"),
    operation: "binarize"
  },
  {
    name: "Malayalam word 1 repeat",
    sourceLang: "mal",
    expected: "അകവൂർ",
    url: localImage("അകവൂർ_22_2655_0.jpg"),
    operation: "normal"
  },
  {
    name: "Tamil word 1 repeat",
    sourceLang: "tam",
    expected: "அகரம்",
    url: localImage("அகரம்_30_670_0.jpg"),
    operation: "normal"
  }
];

function normalize(text) {
  return String(text || "")
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, "");
}

function levenshtein(a, b) {
  const m = a.length;
  const n = b.length;
  if (m === 0) return n;
  if (n === 0) return m;

  const prev = new Array(n + 1);
  const curr = new Array(n + 1);

  for (let j = 0; j <= n; j += 1) {
    prev[j] = j;
  }

  for (let i = 1; i <= m; i += 1) {
    curr[0] = i;
    for (let j = 1; j <= n; j += 1) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      curr[j] = Math.min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost);
    }
    for (let j = 0; j <= n; j += 1) {
      prev[j] = curr[j];
    }
  }

  return prev[n];
}

function similarity(expected, actual) {
  const a = normalize(expected);
  const b = normalize(actual);
  if (!a && !b) return 1;
  if (!a || !b) return 0;
  const distance = levenshtein(a, b);
  const maxLen = Math.max(a.length, b.length);
  return 1 - distance / maxLen;
}

async function waitForHealth(timeoutMs = Number(process.env.OCR_BACKEND_HEALTH_TIMEOUT_MS || 1800000)) {
  const started = Date.now();
  while (Date.now() - started < timeoutMs) {
    try {
      const response = await fetch(`${serverUrl}/api/health`);
      if (response.ok) {
        return await response.json();
      }
    } catch {
      // keep waiting
    }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error("Server did not become healthy in time.");
}

async function runCase(testCase) {
  const response = await fetch(`${serverUrl}/api/transliterate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      filePath: testCase.url,
      sourcelang: testCase.sourceLang,
      tolang: "eng",
      operation: testCase.operation || "normal",
      engine: "tesseract",
      expectedText: mockMode ? testCase.expected : undefined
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
    return {
      ...testCase,
      ok: false,
      error: json?.error || text || `HTTP ${response.status}`
    };
  }

  const recognizedText = json?.recognizedText || "";
  const englishTransliteration = json?.englishTransliteration || "";
  const targetTransliteration = json?.tranliteratedTo || json?.transliteratedTo || "";
  const score = similarity(testCase.expected, recognizedText);
  const verdict = score >= 0.9 ? "exact" : score >= 0.65 ? "close" : "weak";

  return {
    ...testCase,
    ok: true,
    recognizedText,
    englishTransliteration,
    targetTransliteration,
    score,
    verdict,
    raw: json
  };
}

function buildReport(results) {
  const lines = [];
  lines.push("# Indic transliteration batch test");
  lines.push("");
  lines.push(`Tested ${results.length} local images via the website proxy${mockMode ? " using the mock OCR service" : ""}.`);
  lines.push("");
  lines.push("| # | Image | Operation | Expected | Recognized | English transliteration | Score | Verdict |");
  lines.push("|---:|---|---|---|---|---|---:|---|");

  results.forEach((result, index) => {
    const expected = result.expected || "";
    const recognized = result.ok ? result.recognizedText || "" : `ERROR: ${result.error || "failed"}`;
    const english = result.ok ? result.englishTransliteration || "" : "";
    const score = result.ok ? result.score.toFixed(2) : "0.00";
    const verdict = result.ok ? result.verdict : "error";
    lines.push(
      `| ${index + 1} | ${result.name} | ${result.operation || "normal"} | ${escapePipe(expected)} | ${escapePipe(recognized)} | ${escapePipe(english)} | ${score} | ${verdict} |`
    );
  });

  const okResults = results.filter((r) => r.ok);
  const exactCount = okResults.filter((r) => r.verdict === "exact").length;
  const closeCount = okResults.filter((r) => r.verdict === "close").length;
  const weakCount = okResults.filter((r) => r.verdict === "weak").length;
  const avgScore =
    okResults.reduce((sum, r) => sum + r.score, 0) / Math.max(okResults.length, 1);

  lines.push("");
  lines.push("## Summary");
  lines.push("");
  lines.push(`- Exact: ${exactCount}`);
  lines.push(`- Close: ${closeCount}`);
  lines.push(`- Weak: ${weakCount}`);
  lines.push(`- Average score: ${avgScore.toFixed(2)}`);

  return lines.join("\n");
}

function escapePipe(value) {
  return String(value || "").replace(/\|/g, "\\|");
}

async function main() {
  const skipServer = process.argv.includes("--no-server") || process.env.SKIP_SERVER === "1";
  let server = null;
  let serverOutput = "";
  let serverError = "";

  if (!skipServer) {
    server = spawn(process.execPath, ["server.js"], {
      cwd: repoRoot,
      env: {
        ...process.env,
        MOCK_OCR_ECHO: mockMode ? "1" : "",
        PORT: String(port),
        OCR_BACKEND_STARTUP_TIMEOUT_MS: process.env.OCR_BACKEND_STARTUP_TIMEOUT_MS || "1800000",
        OCR_BACKEND_REQUEST_TIMEOUT_MS: process.env.OCR_BACKEND_REQUEST_TIMEOUT_MS || "1800000"
      },
      stdio: ["ignore", "pipe", "pipe"]
    });

    server.stdout.on("data", (chunk) => {
      serverOutput += chunk.toString();
    });
    server.stderr.on("data", (chunk) => {
      serverError += chunk.toString();
    });
  }

  try {
    const health = await waitForHealth();
    console.log(`Server healthy: ${JSON.stringify(health)}`);
    if (mockMode) {
      console.log("Mock mode enabled: source image fetch is skipped and the OCR stub echoes expectedText.");
    }

    const results = [];
    for (const testCase of cases) {
      process.stdout.write(`Testing ${testCase.name} (${testCase.operation})... `);
      const result = await runCase(testCase);
      results.push(result);
      if (result.ok) {
        console.log(`${result.verdict} (${result.score.toFixed(2)})`);
      } else {
        console.log(`error (${result.error})`);
      }
    }

    const report = buildReport(results);
    await fs.writeFile(reportPath, report, "utf8");

    console.log("");
    console.log(report);
  } finally {
    if (server) {
      server.kill();
      await new Promise((resolve) => setTimeout(resolve, 500));
      if (serverOutput.trim()) {
        console.log("\n--- SERVER LOG ---");
        console.log(serverOutput.trim());
      }
      if (serverError.trim()) {
        console.log("\n--- SERVER ERROR ---");
        console.log(serverError.trim());
      }
    }
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
