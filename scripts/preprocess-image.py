import base64
import json
import sys

import cv2
import numpy as np


def read_payload():
    raw = sys.stdin.read()
    if not raw.strip():
        raise ValueError("Missing input payload")
    return json.loads(raw)


def decode_data_url(data_url):
    if not isinstance(data_url, str) or not data_url.startswith("data:"):
        raise ValueError("Expected a data URL")

    header, encoded = data_url.split(",", 1)
    mime_type = "image/png"
    if header.startswith("data:") and ";base64" in header:
        mime_type = header[5:header.index(";base64")]

    data = base64.b64decode(encoded)
    return data, mime_type


def resize_to_target(image, target_dimension):
    height, width = image.shape[:2]
    longest_edge = max(height, width)
    if longest_edge <= 0:
      raise ValueError("Invalid image dimensions")

    if longest_edge <= target_dimension:
        return image

    scale = target_dimension / float(longest_edge)
    interpolation = cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA
    new_width = max(1, int(round(width * scale)))
    new_height = max(1, int(round(height * scale)))
    return cv2.resize(image, (new_width, new_height), interpolation=interpolation)


def preprocess(image_bytes, operation, target_dimension):
    np_buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode image")

    image = resize_to_target(image, target_dimension)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    op = (operation or "normal").strip().lower()
    if op == "invert":
        processed = cv2.bitwise_not(gray)
    elif op == "binarize":
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)
        _, processed = cv2.threshold(
            blurred,
            0,
            255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU,
        )
    else:
        processed = gray

    ok, encoded = cv2.imencode(".png", processed)
    if not ok:
        raise ValueError("Could not encode preprocessed image")

    return encoded.tobytes(), processed.shape[1], processed.shape[0]


def main():
    try:
        payload = read_payload()
        image_bytes, mime_type = decode_data_url(payload.get("imageDataUrl", ""))
        target_dimension = int(payload.get("maxDimension", 900))
        operation = payload.get("operation", "normal")
        processed_bytes, width, height = preprocess(image_bytes, operation, target_dimension)
        data_url = "data:image/png;base64," + base64.b64encode(processed_bytes).decode("ascii")
        json.dump(
            {
                "dataUrl": data_url,
                "mimeType": "image/png",
                "width": width,
                "height": height,
                "sourceMimeType": mime_type,
                "operation": operation,
            },
            sys.stdout,
        )
    except Exception as error:
        json.dump({"error": str(error)}, sys.stdout)
        sys.exit(1)


if __name__ == "__main__":
    main()
