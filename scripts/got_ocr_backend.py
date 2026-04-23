import argparse
import base64
import io
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import torch
from PIL import Image, ImageOps
from huggingface_hub import snapshot_download
from transformers import AutoModelForImageTextToText, AutoProcessor


MODEL_ID = os.environ.get("OCR_MODEL_ID", "stepfun-ai/GOT-OCR-2.0-hf")
MAX_NEW_TOKENS = int(os.environ.get("OCR_MAX_NEW_TOKENS", "1024"))
MAX_IMAGE_SIDE = int(os.environ.get("OCR_MAX_IMAGE_SIDE", "1024"))
LOAD_TIMEOUT_SECONDS = int(os.environ.get("OCR_MODEL_LOAD_TIMEOUT_SECONDS", "0"))

STATE = {
    "status": "starting",
    "backend": "got-ocr",
    "model_id": MODEL_ID,
    "device": "cpu",
    "started_at": time.time(),
    "ready_at": None,
    "error": None,
}

MODEL_LOCK = threading.Lock()
MODEL_PROCESSOR = None
MODEL = None


def to_json_bytes(payload):
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def set_state(**updates):
    with MODEL_LOCK:
        STATE.update(updates)


def current_state():
    with MODEL_LOCK:
        return dict(STATE)


def load_model():
    global MODEL_PROCESSOR, MODEL
    try:
        set_state(status="loading", error=None)
        snapshot_download(repo_id=MODEL_ID)
        processor = AutoProcessor.from_pretrained(MODEL_ID)
        model = AutoModelForImageTextToText.from_pretrained(MODEL_ID)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model.to(device)
        model.eval()
        MODEL_PROCESSOR = processor
        MODEL = model
        set_state(status="ready", device=device, ready_at=time.time(), error=None)
    except Exception as exc:  # pragma: no cover - surfaced in health endpoint
        set_state(status="error", error=str(exc))


def start_background_loader():
    thread = threading.Thread(target=load_model, daemon=True)
    thread.start()
    return thread


def decode_data_url(value):
    if not isinstance(value, str) or not value.startswith("data:"):
        raise ValueError("Expected a data URL")

    header, encoded = value.split(",", 1)
    mime_type = "image/png"
    if ";base64" in header:
        mime_type = header[5:header.index(";base64")]

    return base64.b64decode(encoded), mime_type


def load_image(payload):
    if "imageDataUrl" in payload:
      data, mime_type = decode_data_url(payload["imageDataUrl"])
      image = Image.open(io.BytesIO(data))
      return image.convert("RGB"), mime_type

    if "filePath" in payload:
      path_value = str(payload["filePath"]).strip()
      if not path_value:
        raise ValueError("filePath is required")
      if path_value.startswith("http://") or path_value.startswith("https://"):
        import urllib.request
        with urllib.request.urlopen(path_value, timeout=30) as response:
          data = response.read()
          mime_type = response.headers.get_content_type() or "image/png"
      else:
        with open(path_value, "rb") as handle:
          data = handle.read()
        mime_type = Path(path_value).suffix.lower()
      image = Image.open(io.BytesIO(data))
      return image.convert("RGB"), mime_type

    raise ValueError("imageDataUrl or filePath is required")


def apply_operation(image, operation):
    op = str(operation or "normal").strip().lower()
    if op == "invert":
        image = ImageOps.invert(image)
    elif op == "binarize":
        gray = ImageOps.autocontrast(image.convert("L"))
        threshold = int(os.environ.get("OCR_BINARIZE_THRESHOLD", "160"))
        gray = gray.point(lambda p: 255 if p > threshold else 0)
        image = gray.convert("RGB")

    width, height = image.size
    longest_edge = max(width, height)
    if longest_edge > MAX_IMAGE_SIDE:
        scale = MAX_IMAGE_SIDE / float(longest_edge)
        new_size = (max(1, int(round(width * scale))), max(1, int(round(height * scale))))
        image = image.resize(new_size, Image.Resampling.LANCZOS)

    return image


def recognize(image):
    if MODEL_PROCESSOR is None or MODEL is None:
        raise RuntimeError("Model is not loaded yet")

    with torch.inference_mode():
        inputs = MODEL_PROCESSOR(images=image, return_tensors="pt")
        inputs = {key: value.to(STATE["device"]) for key, value in inputs.items()}
        generated_ids = MODEL.generate(
            **inputs,
            do_sample=False,
            tokenizer=MODEL_PROCESSOR.tokenizer,
            stop_strings="<|im_end|>",
            max_new_tokens=MAX_NEW_TOKENS,
        )

        prompt_length = inputs["input_ids"].shape[1]
        decoded = MODEL_PROCESSOR.decode(
            generated_ids[0, prompt_length:],
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        )

    return decoded.strip()


class RequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        return

    def send_json(self, status_code, payload):
        body = to_json_bytes(payload)
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if urlparse(self.path).path == "/health":
            state = current_state()
            ok = state["status"] == "ready"
            self.send_json(200 if ok else 503, {
                "ok": ok,
                **state,
            })
            return

        self.send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/recognize":
            self.send_json(404, {"ok": False, "error": "Not found"})
            return

        state = current_state()
        if state["status"] != "ready":
            self.send_json(503, {
                "ok": False,
                "error": "Model is not ready",
                **state,
            })
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(content_length)
            payload = json.loads(raw.decode("utf-8") or "{}")
            operation = payload.get("operation", "normal")
            source_lang = str(payload.get("sourceLang") or payload.get("sourcelang") or "eng").strip().lower()
            target_lang = str(payload.get("targetLang") or payload.get("tolang") or "eng").strip().lower()

            image, mime_type = load_image(payload)
            image = apply_operation(image, operation)
            recognized_text = recognize(image)

            self.send_json(200, {
                "ok": True,
                "backend": "got-ocr",
                "modelId": MODEL_ID,
                "device": STATE["device"],
                "confidence": None,
                "recognizedText": recognized_text,
                "sourceLang": source_lang,
                "targetLang": target_lang,
                "operation": operation,
                "inputMimeType": mime_type,
            })
        except Exception as exc:
            self.send_json(500, {
                "ok": False,
                "backend": "got-ocr",
                "error": str(exc),
                **current_state(),
            })


def parse_args():
    parser = argparse.ArgumentParser(description="Local GOT OCR backend")
    parser.add_argument("--port", type=int, default=int(os.environ.get("OCR_BACKEND_PORT", "5055")))
    return parser.parse_args()


def main():
    args = parse_args()
    start_background_loader()

    if LOAD_TIMEOUT_SECONDS > 0:
        deadline = time.time() + LOAD_TIMEOUT_SECONDS
        while time.time() < deadline:
            if current_state()["status"] in {"ready", "error"}:
                break
            time.sleep(0.5)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), RequestHandler)
    print(f"GOT OCR backend listening on http://127.0.0.1:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
