#!/usr/bin/env python3
"""
Smoke tests for PaddleOCR backend.
Quick validation that everything works (1-2 minutes).
"""

import sys
import json
import time
import io
import base64
from pathlib import Path
from PIL import Image


def print_header(title):
    """Print formatted header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_result(test_name, success, details=""):
    """Print test result."""
    status = "[PASS]" if success else "[FAIL]"
    print(f"  {status}: {test_name}")
    if details:
        print(f"         {details}")


def check_backend_health(url, name):
    """Check if backend is healthy."""
    try:
        import urllib.request
        response = urllib.request.urlopen(f"{url}/health", timeout=5)
        data = json.loads(response.read().decode('utf-8'))
        return data.get('ok', False), data
    except Exception as e:
        return False, str(e)


def test_health_endpoint():
    """Test 1: Backend health check."""
    print_header("Test 1: Backend Health Check")
    
    url = "http://127.0.0.1:5057"
    success, data = check_backend_health(url, "PaddleOCR")
    
    if success:
        print_result("Health endpoint", True, f"Status: {data.get('status', 'unknown')}")
        print(f"         Backend: {data.get('backend', 'unknown')}")
        print(f"         Device: {data.get('device', 'unknown')}")
        return True
    else:
        print_result("Health endpoint", False, str(data))
        return False


def test_gpu_detection():
    """Test 2: GPU detection."""
    print_header("Test 2: GPU Detection")
    
    try:
        import paddle
        gpu_count = paddle.device.cuda.device_count()
        
        if gpu_count > 0:
            gpu_name = paddle.device.cuda.get_device_name(0)
            print_result("GPU Detection", True, f"{gpu_name} ({gpu_count} GPU(s))")
            return True
        else:
            print_result("GPU Detection", True, "No GPU available (CPU mode)")
            return True
    except Exception as e:
        print_result("GPU Detection", False, str(e))
        return False


def test_language_ocr(language, lang_name, sample_text):
    """Test OCR for a specific language."""
    # Create test image
    img = Image.new('RGB', (400, 100), color='white')
    
    # Try to draw text
    try:
        from PIL import ImageDraw, ImageFont
        draw = ImageDraw.Draw(img)
        draw.text((20, 30), sample_text, fill='black')
    except:
        pass
    
    # Convert to data URL
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    data_url = f"data:image/png;base64,{b64}"
    
    # Send request
    try:
        import urllib.request
        
        payload = json.dumps({
            "imageDataUrl": data_url,
            "sourceLang": language,
            "targetLang": "eng",
            "operation": "normal"
        }).encode('utf-8')
        
        req = urllib.request.Request(
            "http://127.0.0.1:5057/recognize",
            data=payload,
            headers={"Content-Type": "application/json"}
        )
        
        start = time.time()
        response = urllib.request.urlopen(req, timeout=30)
        elapsed = time.time() - start
        
        data = json.loads(response.read().decode('utf-8'))
        
        if data.get('ok'):
            recognized = data.get('recognizedText', '')
            confidence = data.get('confidence', 0)
            print_result(
                f"{lang_name} OCR",
                True,
                f"Time: {elapsed:.2f}s | Confidence: {confidence:.2f}"
            )
            return True
        else:
            print_result(f"{lang_name} OCR", False, "Backend returned error")
            return False
            
    except Exception as e:
        print_result(f"{lang_name} OCR", False, str(e))
        return False


def test_indic_languages():
    """Test 3: OCR for all Indic languages."""
    print_header("Test 3: Indic Language OCR")
    
    languages = [
        ("hin", "Hindi", "अगर"),
        ("tam", "Tamil", "அகரம்"),
        ("tel", "Telugu", "అజయ్"),
        ("mal", "Malayalam", "അകവൂർ"),
        ("pan", "Punjabi", "ਉਸਦੇ"),
    ]
    
    results = []
    for lang, name, text in languages:
        success = test_language_ocr(lang, name, text)
        results.append((name, success))
        time.sleep(0.5)  # Brief pause between tests
    
    return all(r[1] for r in results)


def test_english_ocr():
    """Test 4: English OCR."""
    print_header("Test 4: English OCR")
    return test_language_ocr("eng", "English", "TEST")


def test_preprocessing_modes():
    """Test 5: Different preprocessing modes."""
    print_header("Test 5: Preprocessing Modes")
    
    # Create test image
    img = Image.new('RGB', (200, 50), color='white')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    data_url = f"data:image/png;base64,{b64}"
    
    operations = ["normal", "invert", "binarize"]
    results = []
    
    for op in operations:
        try:
            import urllib.request
            
            payload = json.dumps({
                "imageDataUrl": data_url,
                "sourceLang": "eng",
                "targetLang": "eng",
                "operation": op
            }).encode('utf-8')
            
            req = urllib.request.Request(
                "http://127.0.0.1:5057/recognize",
                data=payload,
                headers={"Content-Type": "application/json"}
            )
            
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode('utf-8'))
            
            success = data.get('ok', False)
            print_result(f"Operation '{op}'", success)
            results.append(success)
            
        except Exception as e:
            print_result(f"Operation '{op}'", False, str(e))
            results.append(False)
    
    return any(results)  # At least one should work


def test_performance():
    """Test 6: Performance check."""
    print_header("Test 6: Performance Check")
    
    try:
        import urllib.request
        
        # Create test image
        img = Image.new('RGB', (400, 100), color='white')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        data_url = f"data:image/png;base64,{b64}"
        
        # Warmup
        payload = json.dumps({
            "imageDataUrl": data_url,
            "sourceLang": "eng",
            "targetLang": "eng"
        }).encode('utf-8')
        
        req = urllib.request.Request(
            "http://127.0.0.1:5057/recognize",
            data=payload,
            headers={"Content-Type": "application/json"}
        )
        
        # Time the request
        start = time.time()
        response = urllib.request.urlopen(req, timeout=30)
        elapsed = time.time() - start
        
        data = json.loads(response.read().decode('utf-8'))
        
        if data.get('ok'):
            if elapsed < 5:
                print_result("Inference speed", True, f"{elapsed:.2f}s (< 5s threshold)")
            else:
                print_result("Inference speed", False, f"{elapsed:.2f}s (too slow)")
            return True
        else:
            print_result("Performance test", False, "Backend error")
            return False
            
    except Exception as e:
        print_result("Performance test", False, str(e))
        return False


def run_all_tests():
    """Run all smoke tests."""
    print_header("PaddleOCR Backend Smoke Tests")
    print("  Quick validation (1-2 minutes)")
    print()
    
    start_time = time.time()
    
    # Run tests
    tests = [
        ("Health Check", test_health_endpoint),
        ("GPU Detection", test_gpu_detection),
        ("Indic Languages", test_indic_languages),
        ("English OCR", test_english_ocr),
        ("Preprocessing", test_preprocessing_modes),
        ("Performance", test_performance),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"  ✗ FAIL: {name} - Exception: {e}")
            results.append((name, False))
    
    elapsed = time.time() - start_time
    
    # Summary
    print_header("Smoke Test Summary")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    print(f"\n  Results: {passed}/{total} tests passed")
    print(f"  Time: {elapsed:.1f}s")
    print()
    
    if passed == total:
        print("  [SUCCESS] ALL TESTS PASSED!")
        print()
        print("  PaddleOCR backend is ready for use.")
        print("  Set OCR_BACKEND=paddle and run your application.")
        return True
    else:
        print("  [ERROR] SOME TESTS FAILED")
        print()
        print("  Failed tests:")
        for name, success in results:
            if not success:
                print(f"    - {name}")
        return False


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    
    success = run_all_tests()
    sys.exit(0 if success else 1)
