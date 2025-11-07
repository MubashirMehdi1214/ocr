# OCR Models Guide

Comprehensive guide to OCR models supported by the pipeline.

## Supported Models

1. [PaddleOCR](#paddleocr) ⭐ Recommended
2. [DeepSeekOCR](#deepseekocr)
3. [DocTR](#doctr)
4. [EasyOCR](#easyocr)

## PaddleOCR

### Overview
- **Developer**: PaddlePaddle
- **Type**: Open-source, on-premise
- **Languages**: 80+ languages
- **Speed**: ⭐⭐⭐⭐⭐ (Fastest)
- **Accuracy**: ⭐⭐⭐⭐ (High)
- **Cost**: ⭐⭐⭐⭐⭐ (Free)

### Features
- Ultra-lightweight models
- Multi-language support
- Angle classification
- Layout analysis
- GPU acceleration
- Mobile deployment ready

### Configuration

```yaml
models:
  primary_ocr: "paddleocr"
  
  paddleocr:
    lang: "en"  # en, ch, fr, de, es, pt, ru, ar, hi, etc.
    use_angle_cls: true  # Detect text orientation
    use_gpu: true
    det_model_dir: null  # Use default or specify custom
    rec_model_dir: null
    cls_model_dir: null
```

### Performance

| Metric | Value |
|--------|-------|
| Single page (CPU) | 1.5-2.5s |
| Single page (GPU) | 0.3-0.5s |
| Batch 10 pages (GPU) | 2-3s |
| Memory (CPU) | 500MB |
| Memory (GPU) | 1.5GB |
| Accuracy | 95-98% |

### Use Cases
- ✅ High-volume processing
- ✅ Multi-language documents
- ✅ Real-time OCR
- ✅ Cost-sensitive applications
- ✅ On-premise deployment

### Installation

```bash
pip install paddleocr==2.7.3
pip install paddlepaddle==2.6.0  # CPU
# OR
pip install paddlepaddle-gpu==2.6.0  # GPU
```

### Custom Models

```python
from paddleocr import PaddleOCR

# Load custom models
ocr = PaddleOCR(
    det_model_dir='./models/det_model',
    rec_model_dir='./models/rec_model',
    cls_model_dir='./models/cls_model',
    use_gpu=True
)
```

## DeepSeekOCR

### Overview
- **Developer**: DeepSeek
- **Type**: API-based, cloud
- **Languages**: Multiple
- **Speed**: ⭐⭐⭐ (Depends on API)
- **Accuracy**: ⭐⭐⭐⭐⭐ (Very High)
- **Cost**: ⭐⭐⭐ (API pricing)

### Features
- State-of-the-art accuracy
- Complex document handling
- Layout understanding
- Table extraction
- Handwriting recognition
- No local GPU required

### Configuration

```yaml
models:
  primary_ocr: "deepseek"
  
  deepseek:
    api_key: "${DEEPSEEK_API_KEY}"
    endpoint: "https://api.deepseek.com/v1/ocr"
    model: "deepseek-ocr-v1"
```

### Environment Setup

```bash
# .env
DEEPSEEK_API_KEY=your_api_key_here
```

### Performance

| Metric | Value |
|--------|-------|
| Single page | 2-4s (network dependent) |
| Batch processing | Not recommended |
| Cost per 1000 pages | $1-2 |
| Accuracy | 98-99% |

### Use Cases
- ✅ Complex documents
- ✅ High accuracy requirements
- ✅ Handwritten text
- ✅ Table extraction
- ❌ High-volume (expensive)
- ❌ Real-time processing

### Rate Limits

```python
# Implement rate limiting
from tenacity import retry, wait_exponential, stop_after_attempt

@retry(
    wait=wait_exponential(multiplier=1, min=4, max=60),
    stop=stop_after_attempt(3)
)
def call_deepseek_api(image):
    # API call
    pass
```

## DocTR

### Overview
- **Developer**: Mindee
- **Type**: Open-source, on-premise
- **Languages**: English, French
- **Speed**: ⭐⭐⭐ (Moderate)
- **Accuracy**: ⭐⭐⭐⭐ (High)
- **Cost**: ⭐⭐⭐⭐⭐ (Free)

### Features
- Modern architecture (Transformer-based)
- Document layout analysis
- End-to-end trainable
- PyTorch/TensorFlow backends
- Research-friendly

### Configuration

```yaml
models:
  primary_ocr: "doctr"
  
  doctr:
    det_arch: "db_resnet50"  # Detection architecture
    reco_arch: "crnn_vgg16_bn"  # Recognition architecture
    pretrained: true
```

### Available Architectures

**Detection:**
- `db_resnet50` (Recommended)
- `db_mobilenet_v3_large`
- `linknet_resnet18`

**Recognition:**
- `crnn_vgg16_bn` (Recommended)
- `crnn_mobilenet_v3_small`
- `sar_resnet31`
- `master`

### Performance

| Metric | Value |
|--------|-------|
| Single page (CPU) | 3-5s |
| Single page (GPU) | 0.8-1.2s |
| Memory (CPU) | 800MB |
| Memory (GPU) | 2GB |
| Accuracy | 94-97% |

### Use Cases
- ✅ Research and experimentation
- ✅ Custom model training
- ✅ Layout-aware OCR
- ❌ Production (slower than PaddleOCR)

### Installation

```bash
pip install python-doctr[torch]  # PyTorch backend
# OR
pip install python-doctr[tf]  # TensorFlow backend
```

### Custom Training

```python
from doctr.models import ocr_predictor
from doctr.datasets import DocTRDataset

# Load custom model
model = ocr_predictor(
    det_arch='db_resnet50',
    reco_arch='crnn_vgg16_bn',
    pretrained=False
)

# Load weights
model.load_state_dict(torch.load('custom_model.pth'))
```

## EasyOCR

### Overview
- **Developer**: JaidedAI
- **Type**: Open-source, on-premise
- **Languages**: 80+ languages
- **Speed**: ⭐⭐ (Slower)
- **Accuracy**: ⭐⭐⭐⭐ (High)
- **Cost**: ⭐⭐⭐⭐⭐ (Free)

### Features
- Easy to use
- Wide language support
- Good accuracy
- Active community
- Pre-trained models

### Configuration

```yaml
models:
  fallback_ocr: "easyocr"  # Good as fallback
```

### Performance

| Metric | Value |
|--------|-------|
| Single page (CPU) | 5-8s |
| Single page (GPU) | 1.5-2.5s |
| Memory (CPU) | 1GB |
| Memory (GPU) | 2.5GB |
| Accuracy | 93-96% |

### Use Cases
- ✅ Fallback engine
- ✅ Multi-language support
- ✅ Simple integration
- ❌ High-volume (slow)

### Installation

```bash
pip install easyocr==1.7.1
```

## Model Comparison

### Speed Comparison (Single Page)

| Model | CPU | GPU | Batch (10 pages, GPU) |
|-------|-----|-----|----------------------|
| PaddleOCR | 2.0s | 0.4s | 2.5s |
| DeepSeekOCR | 3.0s* | 3.0s* | N/A |
| DocTR | 4.0s | 1.0s | 6.0s |
| EasyOCR | 6.0s | 2.0s | 12.0s |

*Network dependent

### Accuracy Comparison

| Model | Printed Text | Handwritten | Tables | Complex Layout |
|-------|-------------|-------------|--------|----------------|
| PaddleOCR | 97% | 85% | 90% | 92% |
| DeepSeekOCR | 99% | 95% | 98% | 98% |
| DocTR | 96% | 80% | 88% | 94% |
| EasyOCR | 95% | 82% | 85% | 88% |

### Cost Comparison (10,000 pages)

| Model | GPU Cost | API Cost | Total |
|-------|----------|----------|-------|
| PaddleOCR | $3.00 | $0 | $3.00 |
| DeepSeekOCR | $0 | $10-20 | $10-20 |
| DocTR | $4.00 | $0 | $4.00 |
| EasyOCR | $5.00 | $0 | $5.00 |

## Smart Model Selection

The pipeline uses intelligent routing to select the best model:

```python
def select_model(document_type, complexity, budget):
    if budget == "minimal":
        return "paddleocr"
    
    if document_type == "identity_card":
        return "paddleocr"  # High accuracy needed
    
    if complexity == "high":
        return "deepseek"  # Best for complex docs
    
    if document_type == "receipt":
        return "easyocr"  # Simple docs
    
    return "paddleocr"  # Default
```

### Configuration

```yaml
cost_optimization:
  enable_smart_routing: true
  
  routing_rules:
    simple_documents:
      - receipt
      - simple_form
      model: "easyocr"
    
    complex_documents:
      - invoice
      - contract
      model: "paddleocr"
    
    high_accuracy:
      - identity_card
      - passport
      model: "paddleocr"
```

## Model Optimization

### GPU Optimization

```python
# Enable mixed precision
import torch
torch.backends.cudnn.benchmark = True
torch.set_float32_matmul_precision('medium')

# Optimize batch size
optimal_batch_size = calculate_optimal_batch_size(
    gpu_memory=torch.cuda.get_device_properties(0).total_memory,
    image_size=(1920, 1080)
)
```

### CPU Optimization

```python
# Use multiple workers
import multiprocessing
num_workers = multiprocessing.cpu_count()

# Enable OpenMP
os.environ['OMP_NUM_THREADS'] = str(num_workers)
```

### Memory Optimization

```python
# Clear cache periodically
import gc
import torch

def clear_cache():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

# Call after processing batch
clear_cache()
```

## Custom Model Integration

### Adding a New Model

```python
# src/core/ocr_engine.py

class CustomOCREngine(BaseOCREngine):
    """Your custom OCR implementation"""
    
    def initialize(self):
        # Load your model
        self.model = load_custom_model()
        self.initialized = True
    
    def process_image(self, image: np.ndarray) -> OCRResult:
        # Process image
        result = self.model.predict(image)
        
        return OCRResult(
            text=result.text,
            confidence=result.confidence,
            bounding_boxes=result.boxes,
            raw_output=result,
            processing_time=result.time,
            model_used="custom"
        )
    
    def process_batch(self, images: List[np.ndarray]) -> List[OCRResult]:
        # Batch processing
        return [self.process_image(img) for img in images]

# Register in factory
OCREngineFactory._engines['custom'] = CustomOCREngine
```

### Configuration

```yaml
models:
  primary_ocr: "custom"
  
  custom:
    model_path: "./models/custom_model.pth"
    config_path: "./models/custom_config.yaml"
```

## Benchmarking

### Run Benchmarks

```bash
# Benchmark all models
python scripts/benchmark_models.py \
  --models paddleocr,doctr,easyocr \
  --dataset ./test_images \
  --output benchmark_results.json

# Compare specific models
python scripts/compare_models.py \
  --model1 paddleocr \
  --model2 doctr \
  --images ./test_images
```

### Results Format

```json
{
  "paddleocr": {
    "avg_time": 0.45,
    "avg_confidence": 0.96,
    "accuracy": 0.97,
    "memory_usage_mb": 1500
  },
  "doctr": {
    "avg_time": 1.02,
    "avg_confidence": 0.94,
    "accuracy": 0.96,
    "memory_usage_mb": 2000
  }
}
```

## Troubleshooting

### PaddleOCR Issues

```bash
# CUDA out of memory
# Reduce batch size or image resolution

# Model download fails
# Manually download models
mkdir -p ~/.paddleocr/whl/
wget https://paddleocr.bj.bcebos.com/PP-OCRv3/english/en_PP-OCRv3_det_infer.tar
```

### DeepSeekOCR Issues

```bash
# API rate limit
# Implement exponential backoff

# Authentication error
# Check API key in .env file
```

### DocTR Issues

```bash
# Import error
pip install python-doctr[torch] --upgrade

# CUDA version mismatch
pip install torch==2.1.0+cu118 -f https://download.pytorch.org/whl/torch_stable.html
```

## Best Practices

1. **Use PaddleOCR for production** - Best balance of speed and accuracy
2. **Reserve DeepSeekOCR for complex cases** - Use as fallback for difficult documents
3. **Enable GPU when available** - 5-10x speedup
4. **Batch processing** - Process multiple images together
5. **Cache results** - Avoid reprocessing same documents
6. **Monitor performance** - Track accuracy and speed metrics
7. **Regular updates** - Keep models updated for best performance

---

For more information, see README.md or contact support.
