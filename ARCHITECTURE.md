# Architecture Documentation

Detailed technical architecture of the OCR Pipeline.

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                             │
│  Web Browser │ Mobile App │ CLI │ Python SDK │ REST API Client  │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                         API Gateway                              │
│  FastAPI │ Rate Limiting │ Authentication │ Load Balancing      │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                    Pipeline Orchestrator                         │
│  Request Queue │ Task Scheduler │ Result Aggregator             │
└───┬──────────┬──────────┬──────────┬──────────┬─────────────────┘
    │          │          │          │          │
    ▼          ▼          ▼          ▼          ▼
┌────────┐ ┌───────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐
│ Image  │ │  OCR  │ │Classifier│ │Extractor │ │Post-Processor│
│Processor│ │Engine │ │          │ │          │ │              │
└────────┘ └───────┘ └──────────┘ └──────────┘ └──────────────┘
    │          │          │          │          │
    ▼          ▼          ▼          ▼          ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Storage & Cache Layer                       │
│  Redis │ File System │ S3 │ Database │ Model Cache              │
└─────────────────────────────────────────────────────────────────┘
```

## Component Architecture

### 1. API Layer (`src/api/`)

**Purpose**: HTTP interface for document processing

**Components**:
- `app.py`: FastAPI application
- Endpoints: `/process`, `/batch`, `/estimate`, `/metrics`
- Middleware: CORS, rate limiting, authentication
- Request validation: Pydantic models

**Flow**:
```
Request → Validation → Queue → Processing → Response
```

**Scalability**:
- Horizontal: Multiple Uvicorn workers
- Vertical: Async request handling
- Load balancing: Nginx/HAProxy

### 2. Pipeline Orchestrator (`src/pipeline/`)

**Purpose**: Coordinate processing workflow

**Components**:
- `orchestrator.py`: Main pipeline logic
- `OCRPipeline`: Single document processing
- `BatchProcessor`: Batch processing with parallelization

**Workflow**:
```python
def process_document(file_path):
    1. Load document (PDF/Image)
    2. Convert to images (if PDF)
    3. Preprocess images
    4. Run OCR (with retry)
    5. Classify document type
    6. Extract structured data
    7. Post-process results
    8. Return JSON
```

**Design Patterns**:
- **Strategy Pattern**: Pluggable OCR engines
- **Chain of Responsibility**: Processing pipeline
- **Factory Pattern**: Engine creation
- **Observer Pattern**: Progress tracking

### 3. OCR Engine (`src/core/ocr_engine.py`)

**Purpose**: Multi-model OCR abstraction

**Architecture**:
```
BaseOCREngine (Abstract)
    ├── PaddleOCREngine
    ├── DeepSeekOCREngine
    ├── DocTROCREngine
    └── EasyOCREngine

OCREngineFactory
    └── create_engine(type, config) → BaseOCREngine
```

**Interface**:
```python
class BaseOCREngine(ABC):
    def initialize()
    def process_image(image) → OCRResult
    def process_batch(images) → List[OCRResult]
    def cleanup()
```

**Features**:
- Lazy initialization
- Automatic fallback
- Batch optimization
- GPU/CPU switching

### 4. Image Processor (`src/core/image_processor.py`)

**Purpose**: Image preprocessing and optimization

**Pipeline**:
```
Input Image
    ↓
Resize (cost optimization)
    ↓
Denoise (quality improvement)
    ↓
Enhance Contrast (readability)
    ↓
Deskew (alignment)
    ↓
Output Image
```

**Techniques**:
- **Resizing**: Lanczos interpolation
- **Denoising**: Non-local means
- **Contrast**: CLAHE (Contrast Limited Adaptive Histogram Equalization)
- **Deskew**: Hough transform

**Optimization**:
- Batch processing
- Memory-efficient operations
- Configurable quality levels

### 5. Document Classifier (`src/classification/classifier.py`)

**Purpose**: Identify document types

**Approaches**:

1. **Rule-Based**:
```python
keywords = ["invoice", "bill", "total"]
if any(kw in text for kw in keywords):
    return "invoice"
```

2. **Template Matching**:
```python
features = extract_features(image)
similarity = compare_with_templates(features)
if similarity > threshold:
    return template_type
```

3. **Hybrid**:
```python
# Try template first (fast)
if template_match:
    return template_type

# Fall back to text analysis
return rule_based_classification(text)
```

**Classification Tree**:
```
Document
├── Invoice
│   ├── Standard Invoice
│   ├── Credit Note
│   └── Receipt
├── Identity Card
│   ├── Passport
│   ├── Driver License
│   └── National ID
└── Other
    ├── Receipt
    └── Ignore
```

### 6. JSON Extractor (`src/extraction/json_extractor.py`)

**Purpose**: Extract structured data from text

**Architecture**:
```
JSONExtractor
├── extract_invoice() → InvoiceData
├── extract_identity_card() → IdentityCardData
└── extract() → Dict

InvoiceData (dataclass)
├── invoice_number: str
├── invoice_date: str
├── line_items: List[Dict]
├── total: float
└── ...

IdentityCardData (dataclass)
├── document_number: str
├── full_name: str
├── date_of_birth: str
└── ...
```

**Extraction Methods**:
1. **Regex Patterns**: For structured fields
2. **Positional Analysis**: For table data
3. **Context-Aware**: Using surrounding text
4. **Validation**: Cross-field verification

**Example**:
```python
# Extract invoice number
patterns = [
    r'invoice\s*#?\s*:?\s*([A-Z0-9\-]+)',
    r'inv\s*#?\s*:?\s*([A-Z0-9\-]+)',
]

for pattern in patterns:
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        return match.group(1)
```

### 7. Post-Processor (`src/postprocessing/`)

**Purpose**: Refine and validate extracted data

**Components**:

1. **Invoice Merger** (`invoice_merger.py`):
```python
def merge_pages(pages):
    # Group by invoice number
    groups = group_by_invoice(pages)
    
    for group in groups:
        # Merge line items
        all_items = []
        for page in group:
            all_items.extend(page.line_items)
        
        # Use first page header
        header = group[0].header
        
        # Use last page footer (totals)
        footer = group[-1].footer
        
        # Verify consistency
        verify_totals(all_items, footer)
        
        return merged_invoice
```

2. **Data Normalization**:
```python
# Normalize dates
"12/31/2024" → "2024-12-31"

# Normalize amounts
"$1,234.56" → 1234.56

# Clean text
"  Extra   spaces  " → "Extra spaces"
```

3. **Validation**:
```python
# Verify calculations
subtotal + tax == total

# Check required fields
assert invoice_number is not None
assert total > 0

# Validate formats
assert is_valid_date(invoice_date)
```

## Data Flow

### Single Document Processing

```
1. Client uploads file
   ↓
2. API receives and validates
   ↓
3. Save to temporary storage
   ↓
4. Pipeline.process_document()
   ├─ Load file
   ├─ Convert PDF → images
   ├─ Preprocess images
   ├─ OCR each page
   ├─ Classify document
   ├─ Extract data
   └─ Post-process
   ↓
5. Return JSON response
   ↓
6. Cleanup temporary files
```

### Batch Processing

```
1. Client uploads multiple files
   ↓
2. API queues all files
   ↓
3. BatchProcessor.process_with_queue()
   ├─ Create thread pool
   ├─ Process files in parallel
   │  ├─ Worker 1: file1.pdf
   │  ├─ Worker 2: file2.pdf
   │  ├─ Worker 3: file3.pdf
   │  └─ Worker 4: file4.pdf
   └─ Aggregate results
   ↓
4. Return batch results
   ↓
5. Cleanup
```

## Scalability Architecture

### Horizontal Scaling

```
                    ┌─────────────┐
                    │Load Balancer│
                    └──────┬──────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
   ┌────▼────┐       ┌────▼────┐       ┌────▼────┐
   │ Worker 1│       │ Worker 2│       │ Worker 3│
   └────┬────┘       └────┬────┘       └────┬────┘
        │                  │                  │
        └──────────────────┼──────────────────┘
                           │
                    ┌──────▼──────┐
                    │Redis/Queue  │
                    └─────────────┘
```

### Vertical Scaling

```yaml
# Increase resources per worker
resources:
  cpu: 8 cores
  memory: 16GB
  gpu: 1x T4

# Optimize configuration
batch_size: 16
max_workers: 8
```

### Auto-Scaling

```python
# Kubernetes HPA
if cpu_usage > 70%:
    scale_up(replicas + 1)

if cpu_usage < 30%:
    scale_down(replicas - 1)
```

## Performance Optimization

### 1. Batching

```python
# Process multiple images together
batch = [img1, img2, img3, img4]
results = ocr_engine.process_batch(batch)

# 40% faster than sequential
```

### 2. Caching

```python
# Cache OCR results
cache_key = hash(image)
if cache_key in redis:
    return redis.get(cache_key)

result = ocr_engine.process(image)
redis.set(cache_key, result, ttl=24*3600)
```

### 3. GPU Optimization

```python
# Use mixed precision
with torch.cuda.amp.autocast():
    result = model(image)

# Batch size tuning
optimal_batch = gpu_memory / image_memory
```

### 4. Image Optimization

```python
# Resize before processing
if max(width, height) > 1920:
    image = resize(image, max_dim=1920)

# Compress
quality = 85  # Balance quality/size
```

## Security Architecture

### 1. Authentication

```python
# JWT tokens
@app.post("/api/v1/process")
async def process(
    file: UploadFile,
    token: str = Depends(verify_token)
):
    # Process only if token valid
```

### 2. Rate Limiting

```python
# Per-user limits
@limiter.limit("100/minute")
async def process_document():
    pass
```

### 3. Input Validation

```python
# File type validation
allowed_types = ['.pdf', '.png', '.jpg', '.jpeg']
if file.suffix not in allowed_types:
    raise ValueError("Invalid file type")

# Size validation
max_size = 50 * 1024 * 1024  # 50MB
if file.size > max_size:
    raise ValueError("File too large")
```

### 4. Data Privacy

```python
# Automatic cleanup
@app.on_event("shutdown")
async def cleanup():
    delete_temp_files()
    clear_cache()

# No data retention
process_and_delete_immediately()
```

## Monitoring Architecture

### Metrics Collection

```python
# Prometheus metrics
requests_total = Counter('ocr_requests_total')
processing_time = Histogram('ocr_processing_seconds')
errors_total = Counter('ocr_errors_total')

# Record metrics
requests_total.inc()
processing_time.observe(elapsed_time)
```

### Logging

```python
# Structured logging
logger.info("Processing document", extra={
    'document_id': doc_id,
    'document_type': doc_type,
    'processing_time': elapsed,
    'model_used': model_name
})
```

### Health Checks

```python
@app.get("/health")
async def health():
    return {
        'status': 'healthy',
        'models_loaded': pipeline is not None,
        'gpu_available': torch.cuda.is_available()
    }
```

## Deployment Architecture

### Docker

```
Base Image (Python 3.10)
    ↓
Install System Dependencies
    ↓
Install Python Packages
    ↓
Copy Application Code
    ↓
Configure Environment
    ↓
Run Application
```

### Kubernetes

```yaml
Deployment (3 replicas)
    ├── Pod 1 (Worker)
    ├── Pod 2 (Worker)
    └── Pod 3 (Worker)

Service (Load Balancer)
    └── Routes to Pods

ConfigMap (Configuration)
    └── config.yaml

Secret (API Keys)
    └── .env variables
```

## Error Handling

### Retry Logic

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
def process_with_retry(image):
    try:
        return primary_engine.process(image)
    except Exception:
        return fallback_engine.process(image)
```

### Graceful Degradation

```python
try:
    # Try GPU
    result = process_on_gpu(image)
except CUDAError:
    # Fall back to CPU
    result = process_on_cpu(image)
```

## Future Enhancements

1. **Distributed Processing**: Celery + RabbitMQ
2. **Model Serving**: TensorFlow Serving / TorchServe
3. **Real-time Processing**: WebSocket support
4. **Advanced Analytics**: ML-based quality scoring
5. **Multi-tenancy**: Isolated processing per customer
6. **Edge Deployment**: Mobile/IoT support

---

For implementation details, see source code in `src/` directory.
