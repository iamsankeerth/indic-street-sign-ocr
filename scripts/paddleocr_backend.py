#!/usr/bin/env python3
"""
PP-OCRv5 Backend Service for Indic Street Sign Transliteration
HTTP API wrapper around PaddleOCR's PP-OCRv5 model

Usage:
    python paddleocr_backend.py [--port PORT]
"""

import argparse
import base64
import io
import json
import os
import sys
import tempfile
import threading
import time
import traceback
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from urllib.parse import urlparse

# Check for required packages
try:
    from PIL import Image, ImageOps
    import numpy as np
except ImportError as e:
    print(f"Error: Missing required package - {e}")
    sys.exit(1)

try:
    import paddle
    from paddleocr import PaddleOCR
except ImportError as e:
    print(f"Error: PaddleOCR not installed - {e}")
    print("Please install: pip install paddlepaddle-gpu==3.2.1 paddleocr")
    sys.exit(1)

# Configuration
DEFAULT_PORT = int(os.environ.get("PADDLEOCR_BACKEND_PORT", "5057"))
USE_GPU = os.environ.get("PADDLEOCR_USE_GPU", "true").lower() in ("true", "1", "yes")

# Language mapping from ISO codes to PaddleOCR language codes
LANGUAGE_MAP = {
    "hin": "hi", "tam": "ta", "tel": "te", "mal": "ml",
    "pan": "pa", "ben": "bn", "guj": "gu", "kan": "kn",
    "ori": "or", "mar": "mr", "nep": "ne", "san": "sa",
    "eng": "en", "chi": "ch", "jpn": "japan", "kor": "korean",
    "ara": "ar", "tha": "th", "rus": "ru", "fra": "french",
}

DEFAULT_LANG = "en"

# Global state
STATE = {
    "status": "starting",
    "backend": "paddleocr-v5",
    "state": "starting",
    "device": "cpu",
    "gpu_available": False,
    "started_at": time.time(),
    "ready_at": None,
    "error": None,
    "initialized_engines": {},
}

STATE_LOCK = threading.Lock()
OCR_ENGINES = {}


def get_paddleocr_lang(lang_code: str) -> str:
    """Convert ISO language code to PaddleOCR language code."""
    lang_code = lang_code.lower().strip()
    if lang_code in LANGUAGE_MAP:
        return LANGUAGE_MAP[lang_code]
    if len(lang_code) == 2:
        return lang_code
    return DEFAULT_LANG


def initialize_ocr_engine(lang_code: str = "en") -> PaddleOCR:
    """Initialize or retrieve cached PaddleOCR engine."""
    if lang_code in OCR_ENGINES:
        return OCR_ENGINES[lang_code]
    
    print(f"Initializing PaddleOCR engine for language: {lang_code}", flush=True)
    
    ocr = PaddleOCR(
        lang=lang_code
    )
    
    OCR_ENGINES[lang_code] = ocr
    
    with STATE_LOCK:
        STATE["initialized_engines"][lang_code] = {
            "initialized_at": time.time(),
            "use_gpu": USE_GPU,
        }
    
    return ocr


def initialize():
    """Initialize the backend."""
    with STATE_LOCK:
        STATE["status"] = "initializing"
    
    try:
        gpu_available = paddle.device.cuda.device_count() > 0
        device = "gpu" if (USE_GPU and gpu_available) else "cpu"
        
        with STATE_LOCK:
            STATE["gpu_available"] = gpu_available
            STATE["device"] = device
        
        print(f"PaddleOCR backend initializing...", flush=True)
        print(f"Device: {device.upper()}", flush=True)
        print(f"GPU Available: {gpu_available}", flush=True)
        
        if gpu_available:
            print(f"GPU: {paddle.device.cuda.get_device_name(0)}", flush=True)
        
        # Pre-initialize English engine
        initialize_ocr_engine("en")
        
        # Pre-initialize Indic languages
        for lang in ["hi", "ta", "te", "ml", "pa", "bn"]:
            try:
                initialize_ocr_engine(lang)
                print(f"  Initialized {lang}", flush=True)
            except Exception as e:
                print(f"  Failed {lang}: {e}", flush=True)
        
        with STATE_LOCK:
            STATE["status"] = "ready"
            STATE["state"] = "ready"
            STATE["ready_at"] = time.time()
        
        print("PaddleOCR backend ready!", flush=True)
        
    except Exception as exc:
        with STATE_LOCK:
            STATE["status"] = "error"
            STATE["state"] = "error"
            STATE["error"] = str(exc)
        print(f"Initialization error: {exc}", flush=True)
        raise


def decode_data_url(value):
    """Decode base64 data URL."""
    if not isinstance(value, str) or not value.startswith("data:"):
        raise ValueError("Expected a data URL")
    header, encoded = value.split(",", 1)
    return base64.b64decode(encoded)


def preprocess_image(image, operation="normal"):
    """Preprocess image for OCR."""
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    op = str(operation or "normal").strip().lower()
    if op == "invert":
        image = ImageOps.invert(image)
    elif op == "binarize":
        gray = ImageOps.autocontrast(image.convert('L'))
        threshold = 160
        gray = gray.point(lambda p: 255 if p > threshold else 0)
        image = gray.convert('RGB')
    
    return image


def perform_ocr(image: Image.Image, lang_code: str, operation: str = "normal") -> Dict:
    """Perform OCR on an image."""
    paddle_lang = get_paddleocr_lang(lang_code)
    ocr = initialize_ocr_engine(paddle_lang)
    
    # Preprocess
    image = preprocess_image(image, operation)
    
    # Save to temp file (PaddleOCR needs file path)
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
        temp_path = tmp.name
        image.save(temp_path, 'JPEG', quality=95)
    
    try:
        # Run OCR
        result = ocr.predict(temp_path)
        
        # Parse results - new API format
        detections = []
        all_texts = []
        total_confidence = 0
        count = 0
        
        if result and len(result) > 0:
            # New API returns list of dicts
            for item in result:
                rec_texts = item.get('rec_texts', [])
                rec_scores = item.get('rec_scores', [])
                
                for text, score in zip(rec_texts, rec_scores):
                    if text and score > 0.3:  # Filter low confidence
                        detections.append({
                            "text": text,
                            "confidence": float(score),
                        })
                        all_texts.append(text)
                        total_confidence += score
                        count += 1
        
        avg_confidence = total_confidence / count if count > 0 else 0
        
        return {
            "detections": detections,
            "recognized_text": " ".join(all_texts),
            "confidence": round(avg_confidence, 4),
            "num_detections": count,
        }
        
    finally:
        # Cleanup temp file
        try:
            os.unlink(temp_path)
        except:
            pass


class RequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    
    def log_message(self, fmt, *args):
        pass
    
    def send_json(self, status_code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    
    def do_GET(self):
        if urlparse(self.path).path == "/health":
            with STATE_LOCK:
                state = dict(STATE)
            ok = state["status"] == "ready"
            self.send_json(200 if ok else 503, {"ok": ok, **state})
            return
        self.send_json(404, {"ok": False, "error": "Not found"})
    
    def do_POST(self):
        if urlparse(self.path).path != "/recognize":
            self.send_json(404, {"ok": False, "error": "Not found"})
            return
        
        with STATE_LOCK:
            if STATE["status"] != "ready":
                self.send_json(503, {"ok": False, "error": "Not ready", **dict(STATE)})
                return
        
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(content_length)
            payload = json.loads(raw.decode("utf-8") or "{}")
            
            operation = payload.get("operation", "normal")
            source_lang = str(payload.get("sourceLang") or "eng").strip().lower()
            target_lang = str(payload.get("targetLang") or "eng").strip().lower()
            
            if "imageDataUrl" not in payload:
                self.send_json(400, {"ok": False, "error": "imageDataUrl required"})
                return
            
            # Decode image
            data = decode_data_url(payload["imageDataUrl"])
            image = Image.open(io.BytesIO(data))
            
            # Perform OCR
            ocr_result = perform_ocr(image, source_lang, operation)
            
            with STATE_LOCK:
                device = STATE.get("device", "cpu")
            
            self.send_json(200, {
                "ok": True,
                "backend": "paddleocr-v5",
                "modelId": f"PP-OCRv5-{source_lang}",
                "device": device,
                "confidence": ocr_result["confidence"],
                "recognizedText": ocr_result["recognized_text"],
                "detections": ocr_result["detections"],
                "sourceLang": source_lang,
                "targetLang": target_lang,
                "operation": operation,
            })
            
        except Exception as exc:
            self.send_json(500, {
                "ok": False,
                "backend": "paddleocr-v5",
                "error": str(exc),
                "traceback": traceback.format_exc(),
            })


def main():
    parser = argparse.ArgumentParser(description="PP-OCRv5 Backend")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()
    
    threading.Thread(target=initialize, daemon=True).start()
    
    server = ThreadingHTTPServer(("127.0.0.1", args.port), RequestHandler)
    print(f"PP-OCRv5 backend listening on http://127.0.0.1:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
