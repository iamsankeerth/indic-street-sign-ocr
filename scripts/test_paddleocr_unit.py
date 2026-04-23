#!/usr/bin/env python3
"""
Unit tests for PaddleOCR backend.
Tests individual components in isolation.
"""

import unittest
import json
import base64
import io
from pathlib import Path
from PIL import Image


class TestLanguageMapping(unittest.TestCase):
    """Test language code mapping."""
    
    def setUp(self):
        # Import the backend module
        import sys
        sys.path.insert(0, str(Path(__file__).parent))
        from paddleocr_backend import get_paddleocr_lang, LANGUAGE_MAP
        self.get_paddleocr_lang = get_paddleocr_lang
        self.language_map = LANGUAGE_MAP
    
    def test_indic_language_mappings(self):
        """Test that all Indic languages map correctly."""
        test_cases = [
            ("hin", "hi"),
            ("tam", "ta"),
            ("tel", "te"),
            ("mal", "ml"),
            ("pan", "pa"),
            ("ben", "bn"),
            ("guj", "gu"),
            ("kan", "kn"),
            ("mar", "mr"),
            ("nep", "ne"),
        ]
        
        for iso_code, paddle_code in test_cases:
            result = self.get_paddleocr_lang(iso_code)
            self.assertEqual(result, paddle_code, f"Failed for {iso_code}")
    
    def test_english_mapping(self):
        """Test English language mapping."""
        self.assertEqual(self.get_paddleocr_lang("eng"), "en")
        self.assertEqual(self.get_paddleocr_lang("en"), "en")
    
    def test_case_insensitive(self):
        """Test that language codes are case-insensitive."""
        self.assertEqual(self.get_paddleocr_lang("HIN"), "hi")
        self.assertEqual(self.get_paddleocr_lang("Hin"), "hi")
    
    def test_unknown_language_defaults_to_english(self):
        """Test that unknown languages default to English."""
        self.assertEqual(self.get_paddleocr_lang("xyz"), "en")
        self.assertEqual(self.get_paddleocr_lang(""), "en")


class TestImagePreprocessing(unittest.TestCase):
    """Test image preprocessing functions."""
    
    def setUp(self):
        from paddleocr_backend import preprocess_image
        self.preprocess = preprocess_image
    
    def test_normal_operation(self):
        """Test normal operation returns RGB image."""
        # Create test image
        img = Image.new('RGBA', (100, 50), color='red')
        result = self.preprocess(img, "normal")
        
        self.assertEqual(result.mode, 'RGB')
        self.assertEqual(result.size, (100, 50))
    
    def test_invert_operation(self):
        """Test invert operation."""
        # Create white image
        img = Image.new('RGB', (100, 50), color='white')
        result = self.preprocess(img, "invert")
        
        # Check that it's inverted (black)
        self.assertEqual(result.getpixel((0, 0)), (0, 0, 0))
    
    def test_binarize_operation(self):
        """Test binarize operation."""
        # Create grayscale image
        img = Image.new('L', (100, 50), color=128)
        result = self.preprocess(img, "binarize")
        
        # Should be RGB
        self.assertEqual(result.mode, 'RGB')
    
    def test_invalid_operation_defaults_to_normal(self):
        """Test that invalid operations default to normal."""
        img = Image.new('RGB', (100, 50), color='blue')
        result = self.preprocess(img, "invalid_operation")
        
        self.assertEqual(result.mode, 'RGB')


class TestDataUrlDecoding(unittest.TestCase):
    """Test data URL decoding."""
    
    def setUp(self):
        from paddleocr_backend import decode_data_url
        self.decode = decode_data_url
    
    def test_decode_png_data_url(self):
        """Test decoding PNG data URL."""
        # Create a simple image
        img = Image.new('RGB', (10, 10), color='red')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_bytes = buffer.getvalue()
        
        # Create data URL
        b64 = base64.b64encode(img_bytes).decode('utf-8')
        data_url = f"data:image/png;base64,{b64}"
        
        # Decode
        result, mime_type = self.decode(data_url)
        
        self.assertEqual(result, img_bytes)
        self.assertEqual(mime_type, "image/png")
    
    def test_decode_jpeg_data_url(self):
        """Test decoding JPEG data URL."""
        img = Image.new('RGB', (10, 10), color='blue')
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        img_bytes = buffer.getvalue()
        
        b64 = base64.b64encode(img_bytes).decode('utf-8')
        data_url = f"data:image/jpeg;base64,{b64}"
        
        result, mime_type = self.decode(data_url)
        
        self.assertEqual(mime_type, "image/jpeg")
    
    def test_invalid_data_url_raises_error(self):
        """Test that invalid data URLs raise errors."""
        with self.assertRaises(ValueError):
            self.decode("not a data url")
        
        with self.assertRaises(ValueError):
            self.decode("")


class TestGPUDetection(unittest.TestCase):
    """Test GPU detection functionality."""
    
    def test_paddle_gpu_detection(self):
        """Test that PaddlePaddle can detect GPU."""
        try:
            import paddle
            gpu_count = paddle.device.cuda.device_count()
            self.assertIsInstance(gpu_count, int)
            self.assertGreaterEqual(gpu_count, 0)
        except ImportError:
            self.skipTest("PaddlePaddle not installed")


class TestAPIEndpoints(unittest.TestCase):
    """Test HTTP API endpoints (requires running server)."""
    
    @classmethod
    def setUpClass(cls):
        """Check if server is running."""
        import urllib.request
        try:
            response = urllib.request.urlopen(
                "http://127.0.0.1:5057/health",
                timeout=2
            )
            cls.server_available = True
        except:
            cls.server_available = False
    
    def test_health_endpoint(self):
        """Test health endpoint returns valid JSON."""
        if not self.server_available:
            self.skipTest("PaddleOCR backend server not running")
        
        import urllib.request
        response = urllib.request.urlopen("http://127.0.0.1:5057/health")
        data = json.loads(response.read().decode('utf-8'))
        
        self.assertIn('ok', data)
        self.assertIn('status', data)
    
    def test_recognize_endpoint_with_valid_data(self):
        """Test recognize endpoint with valid image."""
        if not self.server_available:
            self.skipTest("PaddleOCR backend server not running")
        
        import urllib.request
        
        # Create simple test image
        img = Image.new('RGB', (100, 50), color='white')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        # Prepare request
        payload = json.dumps({
            "imageDataUrl": f"data:image/png;base64,{b64}",
            "sourceLang": "eng",
            "targetLang": "eng",
            "operation": "normal"
        }).encode('utf-8')
        
        req = urllib.request.Request(
            "http://127.0.0.1:5057/recognize",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        try:
            response = urllib.request.urlopen(req, timeout=30)
            data = json.loads(response.read().decode('utf-8'))
            
            self.assertIn('ok', data)
            self.assertIn('recognizedText', data)
        except urllib.error.HTTPError as e:
            if e.code == 503:
                self.skipTest("Backend not ready yet")
            raise


class TestErrorHandling(unittest.TestCase):
    """Test error handling."""
    
    def test_invalid_image_data(self):
        """Test handling of invalid image data."""
        from paddleocr_backend import decode_data_url
        
        with self.assertRaises(ValueError):
            decode_data_url("invalid")
        
        with self.assertRaises(ValueError):
            decode_data_url("data:text/plain;base64,notanimage")
    
    def test_missing_image_data_url(self):
        """Test that missing imageDataUrl is handled."""
        # This would be tested in integration
        pass


def run_tests():
    """Run all unit tests."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestLanguageMapping))
    suite.addTests(loader.loadTestsFromTestCase(TestImagePreprocessing))
    suite.addTests(loader.loadTestsFromTestCase(TestDataUrlDecoding))
    suite.addTests(loader.loadTestsFromTestCase(TestGPUDetection))
    suite.addTests(loader.loadTestsFromTestCase(TestAPIEndpoints))
    suite.addTests(loader.loadTestsFromTestCase(TestErrorHandling))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    
    print("=" * 70)
    print("PaddleOCR Backend Unit Tests")
    print("=" * 70)
    print()
    
    success = run_tests()
    sys.exit(0 if success else 1)
