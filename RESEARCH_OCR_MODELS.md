# State-of-the-Art OCR Models for Indic Scripts - Research Summary

## Executive Summary

The OCR landscape for Indic scripts (Hindi, Tamil, Telugu, Malayalam, Punjabi, etc.) has evolved significantly with the emergence of **Vision-Language Models (VLMs)** and **Transformer-based architectures**. While traditional CNN-based models like EasyOCR and CRNN remain popular, newer approaches using Qwen2-VL, PaddleOCR-VL, and fine-tuned TrOCR/PARSeq models are showing superior performance for Indian languages.

---

## 1. Transformer-Based OCR Models

### 1.1 TrOCR (Transformer OCR) - Microsoft
**Architecture:** Vision Transformer (ViT) Encoder + BART/RoBERTa Decoder

| Model | Parameters | Languages | HuggingFace Link |
|-------|------------|-----------|------------------|
| `microsoft/trocr-base-printed` | 300M | English (can be fine-tuned) | [Link](https://huggingface.co/microsoft/trocr-base-printed) |
| `microsoft/trocr-large-printed` | 600M | English | [Link](https://huggingface.co/microsoft/trocr-large-printed) |
| `microsoft/trocr-base-handwritten` | 300M | English | [Link](https://huggingface.co/microsoft/trocr-base-handwritten) |
| `trocr-small-hi` | Small | Hindi | [Link](https://huggingface.co/nakamura196/trocr-small-hi) |
| `trocr-sanskrit-ocr` | 300M | Sanskrit | [Link](https://huggingface.co/Piyush3142/trocr-sanskrit-ocr) |
| `TrOCR-Vit-Roberta-bn` | - | Bengali | [Link](https://huggingface.co/Saitomar/TrOCR-Vit-Roberta-bn) |

**Strengths:**
- End-to-end transformer architecture
- Strong pre-training on large synthetic datasets
- Easy to fine-tune on custom Indic datasets
- HuggingFace Transformers integration

**Indic Fine-tuning Status:**
- Community fine-tuned models exist for Hindi, Sanskrit, Bengali
- Requires custom character vocabularies for Indic scripts
- Good starting point for printed text recognition

**Integration:**
```python
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
processor = TrOCRProcessor.from_pretrained("microsoft/trocr-base-printed")
model = VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-base-printed")
```

---

### 1.2 PARSeq (Permuted Autoregressive Sequence Models)
**Paper:** ECCV 2022 - [arXiv:2207.06966](https://arxiv.org/abs/2207.06966)
**GitHub:** [baudm/parseq](https://github.com/baudm/parseq)

**Key Features:**
- Unified model for context-free and context-aware inference
- Permutation Language Modeling for arbitrary decoding
- Bidirectional refinement without standalone language model
- State-of-the-art on multiple STR benchmarks

**Performance Benchmarks:**
| Dataset | Accuracy |
|---------|----------|
| IIIT5k | 99.00% |
| SVT | 97.84% |
| IC13 | 98.13% |
| IC15 | 89.22% |
| SVTP | 96.90% |
| CUTE80 | 98.61% |

**Indic Support:**
- Base model trained on Latin scripts
- Can be fine-tuned for Indic scripts with custom character sets
- Community model: `magles/malayalam-ocr-parseq`

**Integration:**
```python
import torch
model = torch.hub.load('baudm/parseq', 'parseq', pretrained=True).eval()
```

---

## 2. Indic-Specific OCR Models

### 2.1 Hindi OCR Models
| Model | Type | HuggingFace Link |
|-------|------|------------------|
| `Hindi_Offline_Handwritten_OCR` | 200M | [sabaridsnfuji](https://huggingface.co/sabaridsnfuji/Hindi_Offline_Handwritten_OCR) |
| `hindi-ocr` | CRNN | [sameernotes](https://huggingface.co/sameernotes/hindi-ocr) |
| `HindiOCR-VLM` | VLM | [souvikg544](https://huggingface.co/souvikg544/HindiOCR-VLM) |
| `paddle_ocr_hindi` | Paddle | [ianuragbhatt](https://huggingface.co/ianuragbhatt/paddle_ocr_hindi) |
| `hindi-ocr-crnn-ctc` | CRNN | [rajesh-1902](https://huggingface.co/rajesh-1902/hindi-ocr-crnn-ctc) |

### 2.2 Tamil OCR Models
| Model | Type | HuggingFace Link |
|-------|------|------------------|
| `ocr_tamil` | Image-to-Text | [GnanaPrasath](https://huggingface.co/GnanaPrasath/ocr_tamil) |
| `Tamil_Offline_Handwritten_OCR` | 200M | [sabaridsnfuji](https://huggingface.co/sabaridsnfuji/Tamil_Offline_Handwritten_OCR) |
| `tamil_ocr` | CRNN | [CyberBytezz](https://huggingface.co/CyberBytezz/tamil_ocr) |

### 2.3 Telugu OCR Models
| Model | Type | HuggingFace Link |
|-------|------|------------------|
| `deepseek-ocr-telugu-lora` | LoRA | [Yagna1](https://huggingface.co/Yagna1/deepseek-ocr-telugu-lora) |
| `deepseek-ocr-telugu-chitralekha` | 3B | [Yagna1](https://huggingface.co/Yagna1/deepseek-ocr-telugu-chitralekha) |

### 2.4 Malayalam OCR Models
| Model | Type | HuggingFace Link |
|-------|------|------------------|
| `malayalam-printed-ocr-base` | 300M | [meharuhanzz](https://huggingface.co/meharuhanzz/malayalam-printed-ocr-base) |
| `malayalamocr` | 300M | [ashmi123](https://huggingface.co/ashmi123/malayalamocr) |
| `malayalam-ocr-parseq` | PARSeq | [magles](https://huggingface.co/magles/malayalam-ocr-parseq) |

### 2.5 Sanskrit OCR Models
| Model | Type | HuggingFace Link |
|-------|------|------------------|
| `sanskrit-ocr-qwen2vl` | 2B VLM | [snskrt](https://huggingface.co/snskrt/sanskrit-ocr-qwen2vl) |
| `sanskrit-ocr-qwen7vl` | 7B VLM | [13Aluminium](https://huggingface.co/13Aluminium/sanskrit-ocr-qwen7vl) |
| `Sanskrit-Qwen2.5-VL-7B-Instruct-OCR` | 8B VLM | [diabolic6045](https://huggingface.co/diabolic6045/Sanskrit-Qwen2.5-VL-7B-Instruct-OCR) |
| `trocr-sanskrit-ocr` | 300M | [Piyush3142](https://huggingface.co/Piyush3142/trocr-sanskrit-ocr) |
| `sanskrit-byt5-ocr-postcorrection` | 600M | [chronbmm](https://huggingface.co/chronbmm/sanskrit-byt5-ocr-postcorrection) |

---

## 3. Scene Text Recognition (STR) Improvements

### 3.1 Best Models for Scene Text
| Model | Year | Architecture | Key Innovation |
|-------|------|--------------|----------------|
| **PARSeq** | 2022 | Transformer | Permutation Language Modeling |
| **ABINet** | 2021 | Transformer | Autonomous, Bidirectional, Iterative |
| **ViTSTR** | 2021 | ViT | Vision Transformer for STR |
| **TRBA** | 2020 | CNN+Transformer | TPS-ResNet-BiLSTM-Attention |

### 3.2 Indic Scene Text Challenges
- Complex character conjuncts
- Variable baseline (matras above/below)
- Curved and distorted text in natural scenes
- Multiple scripts in same image
- Low-resource training data

**Recommended Approach:**
1. Use PARSeq or ABINet as base architecture
2. Train on synthetic Indic scene text datasets
3. Fine-tune on real-world Indic scene text (if available)

---

## 4. Multi-Language OCR Approaches

### 4.1 EasyOCR
**GitHub:** [JaidedAI/EasyOCR](https://github.com/JaidedAI/EasyOCR)
**Stars:** 29.3k

**Supported Indic Languages:**
- Hindi (Devanagari script)
- Bengali
- Tamil
- Telugu
- Kannada
- Malayalam
- Punjabi (Gurmukhi)
- Gujarati
- Urdu (Arabic script)

**Architecture:** CRAFT Detection + CRNN Recognition

**Usage:**
```python
import easyocr
reader = easyocr.Reader(['hi', 'en'])  # Hindi + English
result = reader.readtext('hindi_image.jpg')
```

**Pros:**
- Ready-to-use, no training required
- 80+ languages supported
- Good for quick prototyping
- Active community

**Cons:**
- Not state-of-the-art accuracy
- Limited support for handwritten text
- Less accurate for complex Indic conjuncts

---

### 4.2 PaddleOCR
**GitHub:** [PaddlePaddle/PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
**Stars:** 76.3k

**Latest:** PP-OCRv5 (2025) + PaddleOCR-VL (Vision-Language Model)

**Indic Language Support:**
- 109 languages including:
  - Devanagari (Hindi, Sanskrit, Marathi, Nepali)
  - Bengali
  - Tamil
  - Telugu
  - Kannada
  - Malayalam
  - Punjabi (Gurmukhi)
  - Gujarati
  - Oriya
  - Tibetan
  - Arabic-based scripts (Urdu, Kashmiri)

**Models:**
| Model | Size | Use Case |
|-------|------|----------|
| PP-OCRv5 | 2M params | Multilingual text recognition |
| PaddleOCR-VL-0.9B | 0.9B | Document parsing |
| PaddleOCR-VL-1.5 | 0.9B | SOTA document parsing (94.5% OmniDocBench) |

**Key Features:**
- PP-DocLayoutV3 for irregular document layout
- Markdown/JSON structured output
- Seal recognition
- Cross-page table merging
- 111 languages support

**Integration:**
```python
from paddleocr import PaddleOCR
ocr = PaddleOCR(use_angle_cls=True, lang='hi')  # Hindi
result = ocr.ocr('hindi_image.jpg', cls=True)
```

---

## 5. Vision-Language Models (VLMs) for OCR

### 5.1 Qwen2-VL Based Models
**Base Model:** Alibaba's Qwen2-VL (2B, 7B, 8B variants)

**OCR-Specific Fine-tunes:**
| Model | Size | Focus Area |
|-------|------|------------|
| `Qwen2-VL-OCR-2B-Instruct` | 2B | General OCR |
| `sanskrit-ocr-qwen2vl` | 2B | Sanskrit |
| `Sanskrit-Qwen2.5-VL-7B-Instruct-OCR` | 8B | Sanskrit (SOTA) |
| `qwen2-5-vl-sanskrit-ocr` | 8B | Sanskrit |
| `Qwen2-VL-2B-OCR` | 2B | General |

**Advantages:**
- Natural language understanding + vision
- Can handle complex instructions
- Good for document understanding beyond just text
- Few-shot learning capability

**Integration:**
```python
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
model = Qwen2VLForConditionalGeneration.from_pretrained("Qwen/Qwen2-VL-2B-Instruct")
processor = AutoProcessor.from_pretrained("Qwen/Qwen2-VL-2B-Instruct")
```

---

## 6. Benchmarks & Accuracy

### 6.1 Standard OCR Benchmarks
| Benchmark | Description | Best Model Accuracy |
|-----------|-------------|---------------------|
| IIIT5K | Word recognition | 99.00% (PARSeq) |
| SVT | Street View Text | 97.84% (PARSeq) |
| ICDAR 2015 | Scene text | 89.22% (PARSeq) |
| CUTE80 | Curved text | 98.61% (PARSeq) |

### 6.2 Indic-Specific Benchmarks
**Note:** Standardized Indic OCR benchmarks are limited. Common evaluation datasets:
- BHDB (Bengali Handwritten Database)
- IAM-style datasets for Indic scripts (limited)
- Synthetic Indic text datasets
- In-house datasets from research papers

**Typical Accuracy Ranges for Indic OCR:**
| Script | Printed | Handwritten | Scene Text |
|--------|---------|-------------|------------|
| Devanagari (Hindi) | 85-95% | 70-80% | 60-75% |
| Bengali | 80-90% | 65-75% | 55-70% |
| Tamil | 85-92% | 70-78% | 60-72% |
| Telugu | 82-90% | 68-76% | 58-70% |
| Malayalam | 80-88% | 65-73% | 55-68% |

---

## 7. Integration Recommendations

### 7.1 For Web Applications (Your Use Case)

**Option 1: EasyOCR (Quick & Simple)**
```javascript
// Backend API approach
// Python server with EasyOCR
```
- Pros: Easy setup, no model training
- Cons: Requires Python backend, moderate accuracy

**Option 2: Transformers.js (Client-Side)**
```javascript
import { pipeline } from '@xenova/transformers';
const ocr = await pipeline('image-to-text', 'Xenova/trocr-small-printed');
```
- Pros: Runs in browser, no backend needed
- Cons: Limited Indic support, requires fine-tuned models

**Option 3: ONNX Runtime Web**
```javascript
import * as ort from 'onnxruntime-web';
// Convert PARSeq or TrOCR to ONNX
```
- Pros: Near-native performance, works in browser
- Cons: Model conversion complexity

**Option 4: PaddleOCR.js (Recommended)**
```javascript
import * as paddleocr from 'paddleocr-js';
// Official browser inference SDK
```
- Pros: SOTA accuracy, official support, PP-OCRv5 in browser
- Cons: Larger bundle size

### 7.2 For Highest Accuracy

**Pipeline:**
1. **Text Detection:** CRAFT (PaddleOCR/EasyOCR) or DBNet
2. **Text Recognition:** PaddleOCR-VL or fine-tuned Qwen2-VL
3. **Post-processing:** Language model for error correction

### 7.3 For Resource-Constrained Environments

**Lightweight Options:**
| Model | Size | Speed | Accuracy |
|-------|------|-------|----------|
| PP-OCRv5 | 2M | Very Fast | Good |
| TrOCR Small | 61M | Fast | Moderate |
| PARSeq-Tiny | Minimal | Very Fast | Good |

---

## 8. Training Your Own Indic OCR Model

### 8.1 Recommended Architecture
**For Printed Text:**
- Base: TrOCR or PARSeq
- Dataset: 100k+ synthetic + 10k+ real samples
- Characters: All unique characters in target script

**For Handwritten Text:**
- Base: TrOCR-Handwritten
- Dataset: 50k+ samples minimum
- Augmentation: Rotation, scaling, noise, elastic deformation

**For Scene Text:**
- Base: PARSeq or ABINet
- Dataset: Synthetic scene text + real street images
- Training: Multi-scale, multi-orientation

### 8.2 Data Sources
- **Synthetic:** TextRecognitionDataGenerator, TRDG
- **Real:** 
  - Google Fonts (Indic scripts)
  - IIIT-H Indic datasets
  - CVIT Indic datasets
  - Custom data collection

---

## 9. Summary & Recommendations

### Best Models by Use Case

| Use Case | Recommended Model | Alternative |
|----------|-------------------|-------------|
| **Quick Prototype** | EasyOCR | PaddleOCR |
| **Production (Web)** | PaddleOCR.js | ONNX Runtime + PARSeq |
| **Highest Accuracy** | PaddleOCR-VL-1.5 | Fine-tuned Qwen2-VL |
| **Sanskrit OCR** | Sanskrit-Qwen2.5-VL-7B | trocr-sanskrit-ocr |
| **Hindi OCR** | HindiOCR-VLM | PP-OCRv5 Hindi |
| **Tamil OCR** | Tamil_Offline_Handwritten_OCR | ocr_tamil |
| **Malayalam OCR** | malayalam-printed-ocr-base | malayalam-ocr-parseq |
| **Multilingual** | PaddleOCR-VL | EasyOCR |
| **Fine-tuning Base** | TrOCR | PARSeq |

### Key Papers to Read
1. **TrOCR:** ["TrOCR: Transformer-based Optical Character Recognition with Pre-trained Models"](https://arxiv.org/abs/2109.10282)
2. **PARSeq:** ["Scene Text Recognition with Permuted Autoregressive Sequence Models"](https://arxiv.org/abs/2207.06966) (ECCV 2022)
3. **PaddleOCR-VL:** ["PaddleOCR-VL: Boosting Multilingual Document Parsing via a 0.9B Ultra-Compact Vision-Language Model"](https://arxiv.org/abs/2510.14528)
4. **Qwen2-VL:** ["Qwen2-VL: Enhancing Vision-Language Model's Perception of the World at Any Resolution"](https://arxiv.org/abs/2409.12191)
5. **PP-OCRv4/v5:** ["PaddleOCR 3.0 Technical Report"](https://arxiv.org/abs/2507.05595)

---

## 10. Quick Start Code

### Using PaddleOCR (Recommended for Indic)
```python
# Installation
pip install paddleocr

# Usage
from paddleocr import PaddleOCR

# Initialize for Hindi
ocr = PaddleOCR(use_angle_cls=True, lang='hi')

# For multiple Indic languages
ocr = PaddleOCR(use_angle_cls=True, lang='hi', 
                det_model_dir='path/to/det',
                rec_model_dir='path/to/rec')

result = ocr.ocr('hindi_document.jpg')
for line in result[0]:
    print(f"Text: {line[1][0]}, Confidence: {line[1][1]}")
```

### Using TrOCR with HuggingFace
```python
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
from PIL import Image

# Load model
processor = TrOCRProcessor.from_pretrained("Piyush3142/trocr-sanskrit-ocr")
model = VisionEncoderDecoderModel.from_pretrained("Piyush3142/trocr-sanskrit-ocr")

# Inference
image = Image.open("sanskrit_text.jpg").convert("RGB")
pixel_values = processor(image, return_tensors="pt").pixel_values
generated_ids = model.generate(pixel_values)
text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
```

### Using Qwen2-VL for OCR
```python
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
import torch

model = Qwen2VLForConditionalGeneration.from_pretrained(
    "snskrt/sanskrit-ocr-qwen2vl",
    torch_dtype=torch.float16,
    device_map="auto"
)
processor = AutoProcessor.from_pretrained("snskrt/sanskrit-ocr-qwen2vl")

# Prepare image and prompt
messages = [{
    "role": "user",
    "content": [
        {"type": "image", "image": "sanskrit_page.jpg"},
        {"type": "text", "text": "Extract all the text from this image."}
    ]
}]

text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
inputs = processor(text=[text], images=[image], return_tensors="pt").to(model.device)

output = model.generate(**inputs, max_new_tokens=512)
result = processor.batch_decode(output, skip_special_tokens=True)[0]
```

---

*Last Updated: April 2026*
*Research compiled from HuggingFace, GitHub, arXiv, and official model documentation*
