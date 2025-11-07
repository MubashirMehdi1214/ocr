# Deployment Guide

Complete guide for deploying the OCR Pipeline in various environments.

## Table of Contents

1. [Local Development](#local-development)
2. [Docker Deployment](#docker-deployment)
3. [Cloud Deployment](#cloud-deployment)
4. [Production Considerations](#production-considerations)
5. [Scaling](#scaling)
6. [Troubleshooting](#troubleshooting)

## Local Development

### Setup

```bash
# Clone and setup
git clone <repo-url>
cd Project_OCR

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Create directories
mkdir -p data/{uploads,outputs,cache} logs models
```

### Running Locally

```bash
# Start API server
python run_api.py

# Or with custom settings
python -m uvicorn src.api.app:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --reload
```

### Development Mode

```bash
# With auto-reload
uvicorn src.api.app:app --reload --log-level debug

# Run tests
pytest tests/ -v

# Check code quality
flake8 src/
black src/
mypy src/
```

## Docker Deployment

### Basic Docker

#### CPU Version

```bash
# Build
docker build -t ocr-pipeline:cpu --target base .

# Run
docker run -d \
  --name ocr-pipeline \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/config.yaml:/app/config.yaml \
  --env-file .env \
  ocr-pipeline:cpu
```

#### GPU Version

```bash
# Build
docker build -t ocr-pipeline:gpu --target gpu .

# Run with GPU
docker run -d \
  --name ocr-pipeline-gpu \
  -p 8000:8000 \
  --gpus all \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/config.yaml:/app/config.yaml \
  --env-file .env \
  ocr-pipeline:gpu
```

### Docker Compose

#### CPU Deployment

```bash
# Start services
docker-compose up -d ocr-api-cpu redis

# View logs
docker-compose logs -f ocr-api-cpu

# Scale workers
docker-compose up -d --scale ocr-api-cpu=3

# Stop
docker-compose down
```

#### GPU Deployment

```bash
# Start with GPU
docker-compose --profile gpu up -d

# Check GPU usage
docker exec ocr-pipeline-gpu nvidia-smi
```

#### With Monitoring

```bash
# Start all services including monitoring
docker-compose --profile monitoring up -d

# Access services:
# - API: http://localhost:8000
# - Prometheus: http://localhost:9090
# - Grafana: http://localhost:3000
```

### Docker Resource Limits

```yaml
# docker-compose.yml
services:
  ocr-api-cpu:
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
        reservations:
          cpus: '2'
          memory: 4G
```

## Cloud Deployment

### AWS Deployment

#### EC2 Instance

```bash
# Launch EC2 instance
# - Instance type: g4dn.xlarge (GPU) or c5.2xlarge (CPU)
# - AMI: Deep Learning AMI (Ubuntu)
# - Storage: 100GB EBS

# SSH into instance
ssh -i key.pem ubuntu@<instance-ip>

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Install NVIDIA Docker (for GPU)
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list
sudo apt-get update && sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker

# Deploy application
git clone <repo-url>
cd Project_OCR
docker-compose up -d

# Setup reverse proxy (Nginx)
sudo apt-get install nginx
# Configure nginx (see nginx.conf example below)
```

#### ECS Deployment

```bash
# Create ECR repository
aws ecr create-repository --repository-name ocr-pipeline

# Build and push image
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
docker build -t ocr-pipeline .
docker tag ocr-pipeline:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/ocr-pipeline:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/ocr-pipeline:latest

# Create ECS task definition
# See ecs-task-definition.json

# Create ECS service
aws ecs create-service \
  --cluster ocr-cluster \
  --service-name ocr-service \
  --task-definition ocr-pipeline \
  --desired-count 2 \
  --launch-type FARGATE
```

#### Lambda + API Gateway (Serverless)

```bash
# Package application
pip install -t package -r requirements.txt
cd package && zip -r ../deployment.zip . && cd ..
zip -g deployment.zip src/ config.yaml

# Create Lambda function
aws lambda create-function \
  --function-name ocr-pipeline \
  --runtime python3.10 \
  --role <lambda-role-arn> \
  --handler lambda_handler.handler \
  --zip-file fileb://deployment.zip \
  --timeout 300 \
  --memory-size 3008

# Create API Gateway
# Configure REST API with Lambda integration
```

### Google Cloud Platform

#### Compute Engine

```bash
# Create instance with GPU
gcloud compute instances create ocr-pipeline \
  --zone=us-central1-a \
  --machine-type=n1-standard-4 \
  --accelerator=type=nvidia-tesla-t4,count=1 \
  --image-family=pytorch-latest-gpu \
  --image-project=deeplearning-platform-release \
  --boot-disk-size=100GB

# SSH and deploy
gcloud compute ssh ocr-pipeline
# Follow Docker deployment steps
```

#### Cloud Run

```bash
# Build and push to GCR
gcloud builds submit --tag gcr.io/<project-id>/ocr-pipeline

# Deploy to Cloud Run
gcloud run deploy ocr-pipeline \
  --image gcr.io/<project-id>/ocr-pipeline \
  --platform managed \
  --region us-central1 \
  --memory 4Gi \
  --cpu 2 \
  --max-instances 10 \
  --allow-unauthenticated
```

### Azure Deployment

#### Container Instances

```bash
# Create resource group
az group create --name ocr-rg --location eastus

# Create container registry
az acr create --resource-group ocr-rg --name ocrregistry --sku Basic

# Build and push
az acr build --registry ocrregistry --image ocr-pipeline:latest .

# Deploy container
az container create \
  --resource-group ocr-rg \
  --name ocr-pipeline \
  --image ocrregistry.azurecr.io/ocr-pipeline:latest \
  --cpu 4 \
  --memory 8 \
  --ports 8000 \
  --environment-variables APP_ENV=production
```

## Production Considerations

### Security

#### 1. API Authentication

```python
# Add to src/api/app.py
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

@app.post("/api/v1/process")
async def process_document(
    file: UploadFile,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    # Verify token
    if not verify_token(credentials.credentials):
        raise HTTPException(status_code=401, detail="Invalid token")
    # ... rest of code
```

#### 2. HTTPS/TLS

```nginx
# nginx.conf
server {
    listen 443 ssl http2;
    server_name api.example.com;
    
    ssl_certificate /etc/ssl/certs/cert.pem;
    ssl_certificate_key /etc/ssl/private/key.pem;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

#### 3. Rate Limiting

```python
# Add to config.yaml
api:
  rate_limit:
    enabled: true
    requests_per_minute: 100
    burst: 20
```

### High Availability

#### Load Balancing

```yaml
# docker-compose.yml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - ocr-api-1
      - ocr-api-2
      - ocr-api-3
  
  ocr-api-1:
    image: ocr-pipeline:latest
    # ... config
  
  ocr-api-2:
    image: ocr-pipeline:latest
    # ... config
  
  ocr-api-3:
    image: ocr-pipeline:latest
    # ... config
```

#### Health Checks

```python
# Kubernetes liveness/readiness probes
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 30
  periodSeconds: 10

readinessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 5
  periodSeconds: 5
```

### Monitoring

#### Prometheus Configuration

```yaml
# monitoring/prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'ocr-pipeline'
    static_configs:
      - targets: ['ocr-api-cpu:8000']
```

#### Grafana Dashboards

```bash
# Import dashboard
curl -X POST http://admin:admin@localhost:3000/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @grafana-dashboard.json
```

### Backup and Recovery

```bash
# Backup data
tar -czf backup-$(date +%Y%m%d).tar.gz data/ logs/ config.yaml

# Backup to S3
aws s3 cp backup-$(date +%Y%m%d).tar.gz s3://ocr-backups/

# Automated backup (cron)
0 2 * * * /path/to/backup.sh
```

## Scaling

### Horizontal Scaling

#### Docker Swarm

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.yml ocr

# Scale service
docker service scale ocr_ocr-api-cpu=5
```

#### Kubernetes

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ocr-pipeline
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ocr-pipeline
  template:
    metadata:
      labels:
        app: ocr-pipeline
    spec:
      containers:
      - name: ocr-pipeline
        image: ocr-pipeline:latest
        ports:
        - containerPort: 8000
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
          limits:
            memory: "8Gi"
            cpu: "4"
---
apiVersion: v1
kind: Service
metadata:
  name: ocr-service
spec:
  selector:
    app: ocr-pipeline
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

Deploy:
```bash
kubectl apply -f k8s/deployment.yaml
kubectl scale deployment ocr-pipeline --replicas=5
```

### Vertical Scaling

```yaml
# Increase resources
services:
  ocr-api-cpu:
    deploy:
      resources:
        limits:
          cpus: '8'
          memory: 16G
```

### Auto-scaling

#### AWS Auto Scaling

```bash
# Create Auto Scaling group
aws autoscaling create-auto-scaling-group \
  --auto-scaling-group-name ocr-asg \
  --launch-configuration-name ocr-lc \
  --min-size 2 \
  --max-size 10 \
  --desired-capacity 3 \
  --target-group-arns <target-group-arn>

# Create scaling policy
aws autoscaling put-scaling-policy \
  --auto-scaling-group-name ocr-asg \
  --policy-name scale-up \
  --scaling-adjustment 1 \
  --adjustment-type ChangeInCapacity
```

#### Kubernetes HPA

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: ocr-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: ocr-pipeline
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

## Troubleshooting

### Common Issues

#### 1. Out of Memory

```bash
# Check memory usage
docker stats

# Increase memory limit
docker run --memory="8g" ...

# Or in docker-compose.yml
deploy:
  resources:
    limits:
      memory: 8G
```

#### 2. GPU Not Detected

```bash
# Check NVIDIA driver
nvidia-smi

# Check Docker GPU support
docker run --rm --gpus all nvidia/cuda:11.8.0-base nvidia-smi

# Reinstall NVIDIA Docker
sudo apt-get purge nvidia-docker2
sudo apt-get install nvidia-docker2
sudo systemctl restart docker
```

#### 3. Slow Processing

```bash
# Enable GPU
# Edit config.yaml
models:
  use_gpu: true

# Increase batch size
processing:
  batch_size: 16

# Use faster model
models:
  primary_ocr: "paddleocr"  # Fastest
```

#### 4. API Timeouts

```bash
# Increase timeout in nginx
proxy_read_timeout 300s;

# Increase uvicorn timeout
uvicorn src.api.app:app --timeout-keep-alive 300

# Or in config.yaml
api:
  timeout: 300
```

### Debugging

```bash
# View logs
docker-compose logs -f ocr-api-cpu

# Enter container
docker exec -it ocr-pipeline bash

# Check processes
ps aux | grep python

# Monitor resources
htop
nvidia-smi -l 1

# Test API
curl -v http://localhost:8000/health
```

### Performance Tuning

```yaml
# config.yaml optimizations
processing:
  batch_size: 16  # Increase for GPU
  max_workers: 8  # Match CPU cores
  
  image_preprocessing:
    resize_max_dimension: 1600  # Reduce for speed
    
cost_optimization:
  enable_smart_routing: true
  cache_aggressive: true
```

## Maintenance

### Updates

```bash
# Pull latest code
git pull origin main

# Rebuild containers
docker-compose build

# Rolling update
docker-compose up -d --no-deps --build ocr-api-cpu

# Kubernetes rolling update
kubectl set image deployment/ocr-pipeline \
  ocr-pipeline=ocr-pipeline:v2
```

### Log Rotation

```bash
# Configure logrotate
cat > /etc/logrotate.d/ocr-pipeline << EOF
/app/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 root root
    sharedscripts
}
EOF
```

### Database Cleanup

```bash
# Clear cache
redis-cli FLUSHDB

# Clean old files
find data/uploads -mtime +7 -delete
find data/outputs -mtime +30 -delete
```

---

For additional support, see README.md or contact support.
