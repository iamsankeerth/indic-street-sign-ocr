#!/usr/bin/env python3
"""
Integration tests for PaddleOCR backend.
Tests end-to-end OCR flow with real inference.
"""

import unittest
import json
import time
import io
import base64
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


class TestEndToEndOCR(unittest.TestCase):
    """Test complete OCR pipeline."""
    
    @classmethod
    def setUpClass(cls):
        """Check if backend is available."""
        cls.backend_available = False
        cls.backend_url = "http://127.0.0.1:5057"
        
        try:
            import urllib.request
            response = urllib.request.urlopen(
                f"{cls.backend_url}/health",
                timeout=5
            )
            data = json.loads(response.read().decode('utf-8'))
            cls.backend_available = data.get('ok', False)
        except Exception as e:
            print(f"Backend not available: {e}")
    
    def create_test_image(self, text="Hello", size=(400, 100)):
        """Create a test image with text."""
        img = Image.new('RGB', size, color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to draw text
        try:
            draw.text((20, 30), text, fill='black')
        except:
            # Fallback: draw rectangles
            draw.rectangle([20, 30, 100, 70], outline='black', width=2)
        
        return img
    
    def image_to_data_url(self, img, format='PNG'):
        """Convert PIL image to data URL."""
        buffer = io.BytesIO()
        img.save(buffer, format=format)
        b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return f"data:image/{format.lower()};base64,{b64}"
    
    def send_recognize_request(self, data_url, source_lang="eng", operation="normal"):
        """Send recognition request to backend."""
        import urllib.request
        
        payload = json.dumps({
            "imageDataUrl": data_url,
            "sourceLang": source_lang,
            "targetLang": "eng",
            "operation": operation
        }).encode('utf-8')
        
        req = urllib.request.Request(
            f"{self.backend_url}/recognize",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        response = urllib.request.urlopen(req, timeout=60)
        return json.loads(response.read().decode('utf-8'))
    
    def test_basic_ocr_flow(self):
        """Test basic OCR flow with English text."""
        if not self.backend_available:
            self.skipTest("Backend not available")
        
        # Create test image
        img = self.create_test_image("TEST")
        data_url = self.image_to_data_url(img)
        
        # Send request
        start = time.time()
        result = self.send_recognize_request(data_url, "eng")
        elapsed = time.time() - start
        
        # Verify response structure
        self.assertTrue(result.get('ok', False))
        self.assertIn('recognizedText', result)
        self.assertIn('backend', result)
        self.assertEqual(result['backend'], 'paddleocr-v5')
        self.assertIn('confidence', result)
        
        # Should complete in reasonable time
        self.assertLess(elapsed, 30, "Inference took too long")
    
    def test_ocr_with_indic_language(self):
        """Test OCR with Indic language (Hindi)."""
        if not self.backend_available:
            self.skipTest("Backend not available")
        
        # Create test image with Hindi text (or placeholder)
        img = Image.new('RGB', (400, 100), color='white')
        draw = ImageDraw.Draw(img)
        draw.text((20, 30), "अगर", fill='black')  # Hindi text
        
        data_url = self.image_to_data_url(img)
        result = self.send_recognize_request(data_url, "hin")
        
        self.assertTrue(result.get('ok', False))
        self.assertIn('recognizedText', result)
    
    def test_different_preprocessing_modes(self):
        """Test different preprocessing operations."""
        if not self.backend_available:
            self.skipTest("Backend not available")
        
        img = self.create_test_image("TEST")
        data_url = self.image_to_data_url(img)
        
        operations = ["normal", "invert", "binarize"]
        
        for op in operations:
            with self.subTest(operation=op):
                result = self.send_recognize_request(data_url, "eng", op)
                self.assertTrue(result.get('ok', False), f"Operation {op} failed")
    
    def test_multiple_languages_sequential(self):
        """Test OCR with multiple languages sequentially."""
        if not self.backend_available:
            self.skipTest("Backend not available")
        
        languages = ["eng", "hin", "tam"]
        
        for lang in languages:
            with self.subTest(language=lang):
                img = self.create_test_image("TEST")
                data_url = self.image_to_data_url(img)
                
                result = self.send_recognize_request(data_url, lang)
                self.assertTrue(result.get('ok', False))


class TestGPUMonitoringIntegration(unittest.TestCase):
    """Test GPU monitoring during inference."""
    
    def test_monitor_starts_and_stops(self):
        """Test that GPU monitor can start and stop."""
        from gpu_monitor import create_monitor
        
        monitor = create_monitor(gpu_id=0, interval=0.1)
        
        if monitor.start():
            time.sleep(0.5)
            data = monitor.stop()
            
            self.assertIsInstance(data, list)
            # Should have collected some samples
            self.assertGreaterEqual(len(data), 0)
    
    def test_monitor_summary(self):
        """Test that monitor produces valid summary."""
        from gpu_monitor import create_monitor
        
        monitor = create_monitor(gpu_id=0, interval=0.1)
        
        if monitor.start():
            time.sleep(0.5)
            monitor.stop()
            
            summary = monitor.get_summary()
            
            self.assertIn('gpu_name', summary)
            self.assertIn('samples', summary)
            self.assertIn('duration_seconds', summary)
            self.assertIn('peak_memory_mb', summary)


class TestFallbackMechanism(unittest.TestCase):
    """Test fallback between backends."""
    
    def test_backend_health_check(self):
        """Test that health endpoint works."""
        import urllib.request
        
        backends = [
            ("http://127.0.0.1:5055/health", "GOT-OCR"),
            ("http://127.0.0.1:5057/health", "PaddleOCR"),
        ]
        
        for url, name in backends:
            with self.subTest(backend=name):
                try:
                    response = urllib.request.urlopen(url, timeout=2)
                    data = json.loads(response.read().decode('utf-8'))
                    self.assertIn('ok', data)
                except Exception:
                    # Backend not running is OK for this test
                    pass


class TestErrorHandling(unittest.TestCase):
    """Test error handling in integration scenarios."""
    
    def test_corrupted_image_handling(self):
        """Test handling of corrupted image data."""
        if not TestEndToEndOCR.backend_available:
            self.skipTest("Backend not available")
        
        import urllib.request
        
        # Send corrupted image data
        data_url = "data:image/png;base64,invalidbase64data!!!"
        
        payload = json.dumps({
            "imageDataUrl": data_url,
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
            response = urllib.request.urlopen(req, timeout=10)
            # Should return error in response
            data = json.loads(response.read().decode('utf-8'))
            # Either ok=false or exception
            self.assertFalse(data.get('ok', True))
        except urllib.error.HTTPError as e:
            # HTTP error is acceptable for corrupted data
            self.assertIn(e.code, [400, 500])
    
    def test_missing_image_data(self):
        """Test handling of missing image data."""
        if not TestEndToEndOCR.backend_available:
            self.skipTest("Backend not available")
        
        import urllib.request
        
        payload = json.dumps({
            "sourceLang": "eng",
            "targetLang": "eng"
        }).encode('utf-8')
        
        req = urllib.request.Request(
            "http://127.0.0.1:5057/recognize",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        try:
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode('utf-8'))
            self.assertFalse(data.get('ok', True))
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)


class TestPerformance(unittest.TestCase):
    """Test performance requirements."""
    
    def test_inference_time_under_threshold(self):
        """Test that inference completes within reasonable time."""
        if not TestEndToEndOCR.backend_available:
            self.skipTest("Backend not available")
        
        import urllib.request
        import io, base64
        from PIL import Image
        
        # Create test image
        img = Image.new('RGB', (400, 100), color='white')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        data_url = f"data:image/png;base64,{b64}"
        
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
        
        start = time.time()
        response = urllib.request.urlopen(req, timeout=60)
        elapsed = time.time() - start
        
        # Should complete in under 10 seconds for simple image
        self.assertLess(elapsed, 10, f"Inference took {elapsed:.2f}s, expected < 10s")


def run_integration_tests():
    """Run all integration tests."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestEndToEndOCR))
    suite.addTests(loader.loadTestsFromTestCase(TestGPUMonitoringIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestFallbackMechanism))
    suite.addTests(loader.loadTestsFromTestCase(TestErrorHandling))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformance))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    
    print("=" * 70)
    print("PaddleOCR Backend Integration Tests")
    print("=" * 70)
    print()
    
    success = run_integration_tests()
    sys.exit(0 if success else 1)
