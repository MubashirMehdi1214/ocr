# Quick Start Guide

Get up and running with the OCR Pipeline in 5 minutes.

## 1. Installation (2 minutes)

```bash
# Clone repository
git clone <repository-url>
cd Project_OCR

# Run setup script
python scripts/setup.py

# Or manually:
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Configuration (1 minute)

```bash
# Copy environment file
cp .env.example .env

# Edit .env (optional - defaults work fine)
# Add DEEPSEEK_API_KEY if using DeepSeek OCR
```

## 3. Test Installation (1 minute)

```bash
# Add a sample PDF to examples/ folder
# Then run demo
python demo.py
```

## 4. Start API Server (1 minute)

```bash
# Start the server
python run_api.py

# Server will start at http://localhost:8000
# API docs at http://localhost:8000/docs
```

## 5. Process Your First Document

### Option A: Using Python

```python
from src.pipeline.orchestrator import OCRPipeline
import yaml

# Load config
with open('config.yaml') as f:
    config = yaml.safe_load(f)

# Initialize pipeline
pipeline = OCRPipeline(config)

# Process document
result = pipeline.process_document('your_invoice.pdf')

# Print results
print(result['extracted_data'])

# Cleanup
pipeline.cleanup()
```

### Option B: Using API

```bash
# Process a document
curl -X POST "http://localhost:8000/api/v1/process" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@invoice.pdf"
```

### Option C: Using Web Interface

1. Open browser: `http://localhost:8000/docs`
2. Click on `/api/v1/process`
3. Click "Try it out"
4. Upload your file
5. Click "Execute"

## Common Use Cases

### Process Multiple Documents

```python
from src.pipeline.orchestrator import OCRPipeline, BatchProcessor
import yaml

with open('config.yaml') as f:
    config = yaml.safe_load(f)

pipeline = OCRPipeline(config)
batch_processor = BatchProcessor(pipeline)

# Process directory
results = batch_processor.process_directory('invoices/')

# Or specific files
files = ['invoice1.pdf', 'invoice2.pdf', 'invoice3.pdf']
results = batch_processor.process_with_queue(files, max_workers=4)

pipeline.cleanup()
```

### Extract Invoice Data

```python
result = pipeline.process_document('invoice.pdf')

invoice = result['extracted_data']
print(f"Invoice #: {invoice['invoice_number']}")
print(f"Date: {invoice['invoice_date']}")
print(f"Total: ${invoice['total']}")
print(f"Items: {len(invoice['line_items'])}")

for item in invoice['line_items']:
    print(f"  - {item['description']}: ${item['amount']}")
```

### Extract ID Card Data

```python
result = pipeline.process_document('id_card.jpg')

id_card = result['extracted_data']
print(f"Name: {id_card['full_name']}")
print(f"DOB: {id_card['date_of_birth']}")
print(f"ID #: {id_card['document_number']}")
```

## Docker Quick Start

### CPU Version

```bash
# Start with Docker Compose
docker-compose up -d ocr-api-cpu

# Check logs
docker-compose logs -f ocr-api-cpu

# Test
curl http://localhost:8000/health
```

### GPU Version

```bash
# Start with GPU support
docker-compose --profile gpu up -d

# Verify GPU
docker exec ocr-pipeline-gpu nvidia-smi
```

## Configuration Tips

### Use GPU (Faster)

```yaml
# config.yaml
models:
  use_gpu: true
```

### Increase Batch Size (More throughput)

```yaml
processing:
  batch_size: 16  # Default: 8
```

### Change Primary Model

```yaml
models:
  primary_ocr: "paddleocr"  # Fast and accurate
  # or "doctr", "easyocr", "deepseek"
```

### Optimize for Cost

```yaml
cost_optimization:
  enable_smart_routing: true
  cache_aggressive: true
  
processing:
  image_preprocessing:
    resize_max_dimension: 1600  # Smaller = cheaper
```

## Troubleshooting

### "Module not found" error

```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### "CUDA out of memory"

```yaml
# Reduce batch size in config.yaml
processing:
  batch_size: 4
```

### "API not responding"

```bash
# Check if server is running
curl http://localhost:8000/health

# Restart server
python run_api.py
```

### Slow processing

```yaml
# Enable GPU
models:
  use_gpu: true

# Increase workers
api:
  workers: 8
```

## Next Steps

- **Read full documentation**: See [README.md](README.md)
- **Deploy to production**: See [DEPLOYMENT.md](DEPLOYMENT.md)
- **Compare models**: See [MODELS.md](MODELS.md)
- **Run benchmarks**: `python scripts/benchmark.py --images examples/`
- **Test API**: `python scripts/test_api.py --file invoice.pdf`

## Support

- **Issues**: GitHub Issues
- **Documentation**: See docs/ folder
- **Examples**: See examples/ folder

## Key Features to Try

1. **Multi-page invoice merging** - Upload a multi-page invoice
2. **Batch processing** - Process 10+ documents at once
3. **Cost estimation** - Check costs before processing
4. **Smart classification** - Automatic document type detection
5. **JSON output** - Structured data extraction

## Performance Expectations

| Operation | CPU | GPU |
|-----------|-----|-----|
| Single page | 2-3s | 0.5-1s |
| 10 pages batch | 20-30s | 3-5s |
| 100 pages | 3-5 min | 30-60s |

## Cost Expectations

- **10,000 pages**: ~$6.50 (19% under target)
- **30,000 pages/month**: ~$19.50/month
- **100,000 pages/month**: ~$65/month

**35% cheaper than VLM APIs** ($10 per 10k pages)

---

**Ready to process documents at scale!** 🚀
