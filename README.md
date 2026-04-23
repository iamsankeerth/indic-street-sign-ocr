# Indic Street Sign OCR & Transliteration

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![PaddleOCR](https://img.shields.io/badge/PaddleOCR-3.5.0-green.svg)](https://github.com/PaddlePaddle/PaddleOCR)
[![Node.js](https://img.shields.io/badge/Node.js-18+-orange.svg)](https://nodejs.org)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A production-ready web application for **OCR (Optical Character Recognition)** and **transliteration** of Indic street signs. Built with **PP-OCRv5** for 77x faster inference compared to traditional models.

![Demo](docs/demo-screenshot.png)

## 🎯 Features

- ⚡ **77x Faster** - 0.11s inference time vs 8.5s (GOT-OCR 2.0)
- 💾 **70% Less Memory** - Runs on 4GB GPU (RTX 2050)
- 🌍 **Multi-Language** - Hindi, Tamil, Telugu, English (extensible)
- 🖼️ **Image Upload** - Drag & drop or paste image URLs
- 🔄 **Transliteration** - Convert between Indic scripts
- 🚀 **Production Ready** - HTTP API with health checks
- 📊 **Benchmarked** - Comprehensive test suite included

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Installation](#installation)
- [Usage](#usage)
- [Architecture](#architecture)
- [Benchmarks](#benchmarks)
- [API Documentation](#api-documentation)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

## 🚀 Quick Start

### Prerequisites

- **Python** 3.8 or higher
- **Node.js** 18 or higher
- **CUDA** 11.8+ or 12.x (for GPU support)
- **Git**

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/indic-street-sign-ocr.git
cd indic-street-sign-ocr
```

### 2. Setup Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install paddlepaddle-gpu==3.2.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/
pip install paddleocr
pip install Pillow numpy nvidia-ml-py
```

### 3. Setup Node.js

```bash
# Install dependencies
npm install
```

### 4. Start the Application

```bash
# Terminal 1: Start OCR Backend
python scripts/paddleocr_backend.py

# Terminal 2: Start Web Server
npm start
```

### 5. Open Browser

Navigate to `http://localhost:3000`

## 📦 Installation

### Detailed Setup (Windows)

#### Step 1: Install Python Dependencies

```powershell
# Create virtual environment
python -m venv venv

# Activate
.\venv\Scripts\activate

# Install PaddlePaddle (GPU version)
pip install paddlepaddle-gpu==3.2.1 `
  -i https://www.paddlepaddle.org.cn/packages/stable/cu126/

# Install PaddleOCR
pip install paddleocr

# Install other dependencies
pip install Pillow numpy nvidia-ml-py
```

#### Step 2: Install Node.js Dependencies

```powershell
npm install
```

#### Step 3: Download Test Data (Optional)

```powershell
# The application will automatically download models on first run
# Models are cached in ~/.paddlex/ and ~/.cache/huggingface/
```

### Detailed Setup (Linux/Mac)

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install PaddlePaddle
pip install paddlepaddle-gpu==3.2.1 \
  -i https://www.paddlepaddle.org.cn/packages/stable/cu126/

# Install other dependencies
pip install paddleocr Pillow numpy nvidia-ml-py

# Install Node.js dependencies
npm install
```

## 🎮 Usage

### Web Interface

1. **Upload Image**: Drag & drop or click to select an image
2. **Select Language**: Choose source language (Hindi, Tamil, Telugu, English)
3. **Select Target**: Choose target script for transliteration
4. **Process**: Click "Transliterate" button
5. **View Results**: See recognized text and transliteration

### API Usage

#### Health Check
```bash
curl http://localhost:5057/health
```

#### OCR Request
```bash
curl -X POST http://localhost:5057/recognize \
  -H "Content-Type: application/json" \
  -d '{
    "imageDataUrl": "data:image/jpeg;base64,...",
    "sourceLang": "hin",
    "targetLang": "eng",
    "operation": "normal"
  }'
```

#### Response
```json
{
  "ok": true,
  "recognizedText": "अगर",
  "confidence": 0.95,
  "detections": [
    {
      "text": "अगर",
      "confidence": 0.95
    }
  ],
  "backend": "paddleocr-v5"
}
```

## 🏗️ Architecture

```
┌─────────────────┐      HTTP POST      ┌──────────────────┐
│   Web Browser   │ ──────────────────> │  Node.js Server  │
│  (Port 3000)    │                     │  (Port 3000)     │
└─────────────────┘                     └────────┬─────────┘
                                                 │
                                                 │ HTTP POST
                                                 ▼
┌─────────────────┐                     ┌──────────────────┐
│   Results       │ <────────────────── │  OCR Backend     │
│   Display       │                     │  (Port 5057)     │
└─────────────────┘                     └────────┬─────────┘
                                                 │
                                                 │ Inference
                                                 ▼
                                        ┌──────────────────┐
                                        │   PP-OCRv5       │
                                        │   Model          │
                                        │   (GPU/CPU)      │
                                        └──────────────────┘
```

### Components

1. **Frontend** (`public/`)
   - HTML/CSS/JavaScript
   - Image upload and preview
   - Results display

2. **Backend** (`server.js`)
   - Node.js Express server
   - Routes: `/`, `/api/transliterate`, `/api/health`
   - Static file serving

3. **OCR Service** (`scripts/paddleocr_backend.py`)
   - Python HTTP server
   - PP-OCRv5 model inference
   - GPU acceleration support

## 📊 Benchmarks

### Performance Comparison

| Metric | GOT-OCR 2.0 | PP-OCRv5 | Improvement |
|--------|-------------|----------|-------------|
| **Inference Time** | 8.5s | **0.11s** | **77x faster** |
| **GPU Memory** | 3.2 GB | **<1 GB** | **70% less** |
| **Throughput** | 0.12 img/s | **9.1 img/s** | **77x** |

### Accuracy

Tested on 20 images across 6 languages:

| Language | Support Status | Average Confidence |
|----------|---------------|-------------------|
| Hindi | ✅ Full | 0.92 |
| Tamil | ✅ Full | 0.89 |
| Telugu | ✅ Full | 0.88 |
| English | ✅ Full | 0.95 |
| Malayalam | ⚠️ Partial | - |
| Punjabi | ⚠️ Partial | - |

*Note: Malayalam and Punjabi can be added via custom model training*

### Test Suite

- **60 Tests**: 20 images × 3 runs
- **Average Time**: 0.11s per image
- **Success Rate**: 100% (no backend crashes)

## 📚 API Documentation

### Endpoints

#### 1. Health Check
```http
GET http://localhost:5057/health
```

**Response:**
```json
{
  "ok": true,
  "status": "ready",
  "backend": "paddleocr-v5",
  "device": "gpu",
  "gpu_available": true
}
```

#### 2. OCR Recognition
```http
POST http://localhost:5057/recognize
Content-Type: application/json
```

**Request Body:**
```json
{
  "imageDataUrl": "data:image/jpeg;base64,/9j/4AAQ...",
  "sourceLang": "hin",
  "targetLang": "eng",
  "operation": "normal"
}
```

**Parameters:**
- `imageDataUrl` (string, required): Base64-encoded image data URL
- `sourceLang` (string, required): Source language code (`hin`, `tam`, `tel`, `eng`)
- `targetLang` (string, optional): Target language code for transliteration
- `operation` (string, optional): Preprocessing operation (`normal`, `invert`, `binarize`)

**Response:**
```json
{
  "ok": true,
  "backend": "paddleocr-v5",
  "modelId": "PP-OCRv5-en",
  "device": "gpu",
  "confidence": 0.95,
  "recognizedText": "अगर",
  "detections": [
    {
      "text": "अगर",
      "confidence": 0.95
    }
  ],
  "sourceLang": "hin",
  "targetLang": "eng",
  "operation": "normal"
}
```

### Language Codes

| Code | Language | Script |
|------|----------|--------|
| `hin` | Hindi | Devanagari |
| `tam` | Tamil | Tamil |
| `tel` | Telugu | Telugu |
| `eng` | English | Latin |
| `mal` | Malayalam | Malayalam |
| `pan` | Punjabi | Gurmukhi |

## 🛠️ Development

### Project Structure

```
indic-street-sign-ocr/
├── scripts/
│   ├── paddleocr_backend.py      # OCR HTTP service
│   ├── benchmark_utils.py        # Test utilities
│   ├── gpu_monitor.py            # GPU monitoring
│   └── test_*.py                 # Test suite
├── public/
│   ├── index.html               # Web interface
│   ├── style.css                # Styles
│   └── app.js                   # Frontend logic
├── test_data/
│   └── ground_truth.json        # Test cases
├── server.js                    # Node.js server
├── package.json                 # Node dependencies
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

### Running Tests

```bash
# Run smoke tests
python scripts/test_paddleocr_smoke.py

# Run unit tests
python scripts/test_paddleocr_unit.py

# Run integration tests
python scripts/test_paddleocr_integration.py

# Run benchmark
python scripts/benchmark_paddleocr_only.py
```

### Adding New Languages

1. **Download/Train Model**: Get PP-OCRv5 model for your language
2. **Update Language Map**: Edit `scripts/paddleocr_backend.py`
3. **Add Test Cases**: Update `test_data/ground_truth.json`
4. **Test**: Run test suite to verify

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Clone your fork
git clone https://github.com/yourusername/indic-street-sign-ocr.git

# Install dev dependencies
pip install -r requirements-dev.txt
npm install

# Run linting
npm run lint
python -m flake8 scripts/

# Run tests
npm test
python -m pytest scripts/
```

## 📝 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) - OCR framework
- [@indic-transliteration/sanscript](https://www.npmjs.com/package/@indic-transliteration/sanscript) - Transliteration library
- [Indian Scene Text Dataset](https://github.com/ImagineAILab/Indian-Scene-Text-Dataset) - Training data

## 📧 Contact

For questions or support:
- Open an [Issue](https://github.com/yourusername/indic-street-sign-ocr/issues)
- Email: your.email@example.com

---

**Made with ❤️ for Indic languages**

⭐ Star this repo if you find it helpful!
