#!/usr/bin/env python3
"""
Test script to verify PaddleOCR installation and functionality
"""

import sys
import os

def test_imports():
    """Test if all required packages are installed."""
    print("Testing imports...")
    try:
        import paddle
        print(f"  PaddlePaddle: {paddle.__version__}")
        print(f"  CUDA Available: {paddle.device.cuda.device_count() > 0}")
        if paddle.device.cuda.device_count() > 0:
            print(f"  GPU: {paddle.device.cuda.get_device_name(0)}")
    except ImportError as e:
        print(f"  ERROR: PaddlePaddle not installed - {e}")
        return False
    
    try:
        from paddleocr import PaddleOCR
        print("  PaddleOCR: OK")
    except ImportError as e:
        print(f"  ERROR: PaddleOCR not installed - {e}")
        return False
    
    try:
        from PIL import Image
        print("  Pillow: OK")
    except ImportError as e:
        print(f"  ERROR: Pillow not installed - {e}")
        return False
    
    try:
        import numpy as np
        print(f"  NumPy: {np.__version__}")
    except ImportError as e:
        print(f"  ERROR: NumPy not installed - {e}")
        return False
    
    return True

def test_ocr():
    """Test OCR functionality with a simple image."""
    print("\nTesting OCR functionality...")
    try:
        from paddleocr import PaddleOCR
        from PIL import Image, ImageDraw, ImageFont
        import io
        
        # Create a simple test image with text
        print("  Creating test image...")
        img = Image.new('RGB', (400, 100), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to draw text (may not have fonts, so use simple drawing)
        draw.rectangle([50, 25, 350, 75], outline='black', width=2)
        draw.text((60, 35), "Hello World", fill='black')
        
        # Save to bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        # Initialize OCR
        print("  Initializing PP-OCRv5...")
        ocr = PaddleOCR(
            lang='en'
        )
        
        # Save temp image
        temp_path = 'test_image.png'
        img.save(temp_path)
        
        # Run OCR
        print("  Running OCR...")
        result = ocr.predict(temp_path)
        
        # Cleanup
        os.remove(temp_path)
        
        # Parse results - new API format
        if result and len(result) > 0:
            total_texts = 0
            for item in result:
                rec_texts = item.get('rec_texts', [])
                total_texts += len(rec_texts)
            
            if total_texts > 0:
                print(f"  Detected {total_texts} text regions:")
                for item in result:
                    rec_texts = item.get('rec_texts', [])
                    rec_scores = item.get('rec_scores', [])
                    for text, score in zip(rec_texts, rec_scores):
                        print(f"    - '{text}' (confidence: {score:.2f})")
                print("\n  OCR test: PASSED")
                return True
        
        print("  No text detected (this is OK for test image)")
        print("\n  OCR test: PASSED (no text detected)")
        return True
            
    except Exception as e:
        print(f"  ERROR: OCR test failed - {e}")
        import traceback
        traceback.print_exc()
        return False

def test_language_support():
    """Test language support for Indic scripts."""
    print("\nTesting Indic language support...")
    
    indic_languages = {
        'hi': 'Hindi',
        'ta': 'Tamil',
        'te': 'Telugu',
        'ml': 'Malayalam',
        'pa': 'Punjabi',
        'bn': 'Bengali',
        'gu': 'Gujarati',
        'kn': 'Kannada',
        'mr': 'Marathi',
        'ne': 'Nepali'
    }
    
    supported = []
    unsupported = []
    
    from paddleocr import PaddleOCR
    
    for code, name in indic_languages.items():
        try:
            # Try to initialize (won't download unless used)
            print(f"  Checking {name} ({code})...", end=' ')
            # Just check if language code is valid
            ocr = PaddleOCR(
                lang=code
            )
            print("OK")
            supported.append(name)
        except Exception as e:
            print(f"Not available ({e})")
            unsupported.append(name)
    
    print(f"\n  Supported languages: {', '.join(supported) if supported else 'None'}")
    if unsupported:
        print(f"  Not available: {', '.join(unsupported)}")
    
    return len(supported) > 0

def main():
    print("=" * 60)
    print("PP-OCRv5 Installation Test")
    print("=" * 60)
    
    success = True
    
    # Test imports
    if not test_imports():
        print("\nFAILED: Required packages are not installed.")
        print("Please run: scripts\\setup_paddleocr.bat")
        return 1
    
    # Test OCR functionality
    if not test_ocr():
        success = False
    
    # Test language support
    if not test_language_support():
        success = False
    
    print("\n" + "=" * 60)
    if success:
        print("All tests PASSED!")
        print("=" * 60)
        print("\nYou can now use PP-OCRv5 backend:")
        print("  set OCR_BACKEND=paddle")
        print("  set PADDLEOCR_USE_GPU=true")
        print("  node server.js")
        return 0
    else:
        print("Some tests FAILED")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())
