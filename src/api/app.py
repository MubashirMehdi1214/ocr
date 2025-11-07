"""
FastAPI Application for OCR Pipeline
Provides REST API endpoints for document processing
"""

import os
import time
import yaml
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from loguru import logger
import tempfile
import shutil

from ..pipeline.orchestrator import OCRPipeline, BatchProcessor
from ..utils.monitoring import MetricsCollector


# Load configuration
config_path = Path(__file__).parent.parent.parent / 'config.yaml'
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Initialize FastAPI app
app = FastAPI(
    title="OCR Pipeline API",
    description="Enterprise OCR pipeline with classification and structured extraction",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize pipeline
pipeline = None
metrics = MetricsCollector()


@app.on_event("startup")
async def startup_event():
    """Initialize pipeline on startup"""
    global pipeline
    logger.info("Starting OCR Pipeline API")
    pipeline = OCRPipeline(config)
    logger.info("Pipeline initialized successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global pipeline
    if pipeline:
        pipeline.cleanup()
    logger.info("Pipeline shutdown completed")


# Request/Response Models
class ProcessResponse(BaseModel):
    """Response model for document processing"""
    status: str
    document_type: str
    extracted_data: dict
    metadata: dict
    processing_time: float


class BatchProcessResponse(BaseModel):
    """Response model for batch processing"""
    status: str
    total_documents: int
    successful: int
    failed: int
    results: List[dict]
    total_processing_time: float


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    uptime: float
    models_loaded: bool


# API Endpoints
@app.get("/", response_model=dict)
async def root():
    """Root endpoint"""
    return {
        "service": "OCR Pipeline API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "process": "/api/v1/process",
            "batch": "/api/v1/batch",
            "estimate": "/api/v1/estimate"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    global pipeline
    
    uptime = time.time() - app.state.start_time if hasattr(app.state, 'start_time') else 0
    
    return HealthResponse(
        status="healthy" if pipeline else "initializing",
        version="1.0.0",
        uptime=uptime,
        models_loaded=pipeline is not None
    )


@app.post("/api/v1/process", response_model=ProcessResponse)
async def process_document(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Process a single document (PDF or image)
    
    Args:
        file: Document file to process
    
    Returns:
        Structured JSON with extracted data
    """
    global pipeline
    
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    start_time = time.time()
    temp_file = None
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp:
            shutil.copyfileobj(file.file, temp)
            temp_file = temp.name
        
        logger.info(f"Processing uploaded file: {file.filename}")
        
        # Process document
        result = pipeline.process_document(temp_file)
        
        processing_time = time.time() - start_time
        
        # Update metrics
        metrics.record_request(processing_time, success=True)
        
        # Extract key information
        metadata = result.get('metadata', {})
        classification = result.get('classification', {})
        extracted_data = result.get('extracted_data', {})
        
        # Handle multi-page invoice case
        if 'invoices' in result:
            extracted_data = result['invoices']
        
        return ProcessResponse(
            status="success",
            document_type=classification.get('document_type', metadata.get('document_type', 'unknown')),
            extracted_data=extracted_data,
            metadata=metadata,
            processing_time=processing_time
        )
    
    except Exception as e:
        logger.error(f"Error processing document: {e}")
        metrics.record_request(time.time() - start_time, success=False)
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        # Cleanup temp file
        if temp_file and os.path.exists(temp_file):
            os.unlink(temp_file)


@app.post("/api/v1/batch", response_model=BatchProcessResponse)
async def process_batch(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Process multiple documents in batch
    
    Args:
        files: List of document files to process
    
    Returns:
        Batch processing results
    """
    global pipeline
    
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    start_time = time.time()
    temp_files = []
    
    try:
        # Save all uploaded files
        for file in files:
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp:
                shutil.copyfileobj(file.file, temp)
                temp_files.append(temp.name)
        
        logger.info(f"Processing batch of {len(files)} files")
        
        # Process batch
        batch_processor = BatchProcessor(pipeline)
        results = batch_processor.process_with_queue(temp_files, max_workers=4)
        
        # Count successes and failures
        successful = sum(1 for r in results if r['status'] == 'success')
        failed = len(results) - successful
        
        processing_time = time.time() - start_time
        
        # Update metrics
        metrics.record_batch(len(files), processing_time)
        
        return BatchProcessResponse(
            status="completed",
            total_documents=len(files),
            successful=successful,
            failed=failed,
            results=results,
            total_processing_time=processing_time
        )
    
    except Exception as e:
        logger.error(f"Error processing batch: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        # Cleanup temp files
        for temp_file in temp_files:
            if os.path.exists(temp_file):
                os.unlink(temp_file)


@app.post("/api/v1/estimate")
async def estimate_cost(files: List[UploadFile] = File(...)):
    """
    Estimate processing cost for documents
    
    Args:
        files: List of document files
    
    Returns:
        Cost estimation
    """
    global pipeline
    
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    temp_files = []
    
    try:
        # Save files temporarily
        for file in files:
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp:
                shutil.copyfileobj(file.file, temp)
                temp_files.append(temp.name)
        
        # Estimate cost
        estimation = pipeline.estimate_cost(temp_files)
        
        return JSONResponse(content=estimation)
    
    except Exception as e:
        logger.error(f"Error estimating cost: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        # Cleanup
        for temp_file in temp_files:
            if os.path.exists(temp_file):
                os.unlink(temp_file)


@app.get("/api/v1/metrics")
async def get_metrics():
    """Get processing metrics"""
    return JSONResponse(content=metrics.get_metrics())


@app.get("/api/v1/models")
async def get_models():
    """Get available OCR models"""
    from ..core.ocr_engine import OCREngineFactory
    
    return {
        "available_models": OCREngineFactory.get_available_engines(),
        "primary_model": config.get('models', {}).get('primary_ocr', 'paddleocr'),
        "fallback_model": config.get('models', {}).get('fallback_ocr', 'easyocr')
    }


@app.get("/api/v1/config")
async def get_config():
    """Get current configuration (sanitized)"""
    # Remove sensitive information
    safe_config = config.copy()
    if 'models' in safe_config and 'deepseek' in safe_config['models']:
        if 'api_key' in safe_config['models']['deepseek']:
            safe_config['models']['deepseek']['api_key'] = "***REDACTED***"
    
    return JSONResponse(content=safe_config)


# Store start time
@app.on_event("startup")
async def set_start_time():
    app.state.start_time = time.time()


def run_server(host: str = "0.0.0.0", port: int = 8000, workers: int = 4):
    """Run the API server"""
    uvicorn.run(
        "src.api.app:app",
        host=host,
        port=port,
        workers=workers,
        log_level="info",
        reload=False
    )


if __name__ == "__main__":
    run_server()
