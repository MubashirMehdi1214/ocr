"""
Main OCR Pipeline Orchestrator
Coordinates all components: preprocessing, OCR, classification, extraction, post-processing
"""

import time
from typing import List, Dict, Any, Optional
from pathlib import Path
import numpy as np
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from ..core.ocr_engine import OCREngineFactory, OCRResult
from ..core.image_processor import ImageProcessor, PDFProcessor
from ..classification.classifier import HybridClassifier, SmartRouter
from ..extraction.json_extractor import JSONExtractor
from ..postprocessing.invoice_merger import PostProcessor


class OCRPipeline:
    """Main OCR pipeline orchestrator"""
    
    def __init__(self, config: Dict):
        self.config = config
        
        # Initialize components
        self.image_processor = ImageProcessor(config.get('processing', {}))
        self.pdf_processor = PDFProcessor(dpi=config.get('processing', {}).get('image_preprocessing', {}).get('dpi', 300))
        
        # Initialize OCR engines
        self.primary_engine_type = config.get('models', {}).get('primary_ocr', 'paddleocr')
        self.fallback_engine_type = config.get('models', {}).get('fallback_ocr', 'easyocr')
        
        self.primary_engine = OCREngineFactory.create_engine(
            self.primary_engine_type,
            config.get('models', {})
        )
        self.primary_engine.initialize()
        
        self.fallback_engine = None  # Lazy initialization
        
        # Initialize other components
        self.classifier = HybridClassifier(config)
        self.extractor = JSONExtractor(config)
        self.post_processor = PostProcessor(config)
        self.router = SmartRouter(config)
        
        # Configuration
        self.batch_size = config.get('processing', {}).get('batch_size', 8)
        self.enable_batching = config.get('processing', {}).get('optimization', {}).get('enable_batching', True)
        
        logger.info(f"OCR Pipeline initialized with {self.primary_engine_type} as primary engine")
    
    def process_document(self, file_path: str) -> Dict[str, Any]:
        """Process a single document (PDF or image)"""
        
        start_time = time.time()
        file_path = Path(file_path)
        
        logger.info(f"Processing document: {file_path}")
        
        try:
            # Step 1: Load and convert to images
            if file_path.suffix.lower() == '.pdf':
                images = self.pdf_processor.pdf_to_images(str(file_path))
            else:
                # Load single image
                import cv2
                image = cv2.imread(str(file_path))
                if image is None:
                    raise ValueError(f"Failed to load image: {file_path}")
                images = [image]
            
            logger.info(f"Loaded {len(images)} page(s)")
            
            # Step 2: Process pages
            results = self.process_pages(images)
            
            # Step 3: Determine document type from first page
            first_result = results[0] if results else {}
            classification = first_result.get('classification', {})
            document_type = classification.get('document_type', 'unknown')
            
            # Step 4: Post-process (merge multi-page invoices)
            final_result = self.post_processor.process(results, document_type)
            
            # Add metadata
            processing_time = time.time() - start_time
            final_result['metadata'] = {
                'file_name': file_path.name,
                'total_pages': len(images),
                'processing_time': processing_time,
                'document_type': document_type,
                'primary_engine': self.primary_engine_type
            }
            
            logger.info(f"Document processed successfully in {processing_time:.2f}s")
            return final_result
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            raise
    
    def process_pages(self, images: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Process multiple pages"""
        
        results = []
        
        if self.enable_batching and len(images) > 1:
            # Batch processing
            batches = self.image_processor.create_batches(images, self.batch_size)
            
            for batch_idx, batch in enumerate(batches):
                logger.info(f"Processing batch {batch_idx + 1}/{len(batches)}")
                batch_results = self._process_batch(batch)
                results.extend(batch_results)
        else:
            # Sequential processing
            for idx, image in enumerate(images):
                logger.info(f"Processing page {idx + 1}/{len(images)}")
                result = self._process_single_page(image)
                results.append(result)
        
        return results
    
    def _process_batch(self, images: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Process a batch of images"""
        
        # Preprocess all images
        processed_images = []
        for image in images:
            processed = self.image_processor.preprocess_image(image)
            processed_images.append(processed.image)
        
        # Batch OCR
        try:
            ocr_results = self.primary_engine.process_batch(processed_images)
        except Exception as e:
            logger.warning(f"Batch OCR failed: {e}, falling back to sequential")
            ocr_results = []
            for img in processed_images:
                ocr_results.append(self.primary_engine.process_image(img))
        
        # Process each result
        results = []
        for ocr_result in ocr_results:
            result = self._process_ocr_result(ocr_result)
            results.append(result)
        
        return results
    
    def _process_single_page(self, image: np.ndarray) -> Dict[str, Any]:
        """Process a single page"""
        
        # Step 1: Preprocess image
        processed = self.image_processor.preprocess_image(image)
        
        # Step 2: Run OCR with retry logic
        ocr_result = self._run_ocr_with_retry(processed.image)
        
        # Step 3: Process OCR result
        result = self._process_ocr_result(ocr_result)
        
        # Add preprocessing info
        result['preprocessing'] = {
            'original_size': processed.original_size,
            'processed_size': processed.processed_size,
            'compression_ratio': processed.compression_ratio,
            'steps_applied': processed.preprocessing_applied
        }
        
        return result
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _run_ocr_with_retry(self, image: np.ndarray) -> OCRResult:
        """Run OCR with retry logic"""
        
        try:
            return self.primary_engine.process_image(image)
        except Exception as e:
            logger.warning(f"Primary OCR engine failed: {e}, trying fallback")
            
            # Initialize fallback engine if needed
            if self.fallback_engine is None:
                self.fallback_engine = OCREngineFactory.create_engine(
                    self.fallback_engine_type,
                    self.config.get('models', {})
                )
                self.fallback_engine.initialize()
            
            return self.fallback_engine.process_image(image)
    
    def _process_ocr_result(self, ocr_result: OCRResult) -> Dict[str, Any]:
        """Process OCR result through classification and extraction"""
        
        # Step 1: Classify document
        classification = self.classifier.classify_with_ocr(None, ocr_result.text)
        
        # Step 2: Check if should process
        if not self.classifier.rule_classifier.should_process(classification):
            logger.info(f"Skipping document type: {classification.document_type}")
            return {
                'classification': {
                    'document_type': classification.document_type,
                    'confidence': classification.confidence,
                    'requires_ocr': classification.requires_ocr,
                    'skipped': True
                },
                'text': ocr_result.text
            }
        
        # Step 3: Extract structured data
        extracted_data = self.extractor.extract(
            ocr_result.text,
            classification.document_type
        )
        
        # Step 4: Post-process extracted data
        extracted_data = self.post_processor.normalize_dates(extracted_data)
        extracted_data = self.post_processor.validate_amounts(extracted_data)
        
        # Build result
        result = {
            'text': ocr_result.text,
            'classification': {
                'document_type': classification.document_type,
                'confidence': classification.confidence,
                'requires_ocr': classification.requires_ocr,
                'matched_keywords': classification.matched_keywords
            },
            'extracted_data': extracted_data,
            'ocr_metadata': {
                'confidence': ocr_result.confidence,
                'processing_time': ocr_result.processing_time,
                'model_used': ocr_result.model_used
            }
        }
        
        return result
    
    def process_batch_documents(self, file_paths: List[str]) -> List[Dict[str, Any]]:
        """Process multiple documents"""
        
        results = []
        
        for file_path in file_paths:
            try:
                result = self.process_document(file_path)
                results.append({
                    'file_path': file_path,
                    'status': 'success',
                    'result': result
                })
            except Exception as e:
                logger.error(f"Failed to process {file_path}: {e}")
                results.append({
                    'file_path': file_path,
                    'status': 'error',
                    'error': str(e)
                })
        
        return results
    
    def estimate_cost(self, file_paths: List[str]) -> Dict[str, Any]:
        """Estimate processing cost for documents"""
        
        total_pages = 0
        total_cost = 0.0
        
        for file_path in file_paths:
            file_path = Path(file_path)
            
            if file_path.suffix.lower() == '.pdf':
                # Estimate pages in PDF
                try:
                    import PyPDF2
                    with open(file_path, 'rb') as f:
                        pdf = PyPDF2.PdfReader(f)
                        pages = len(pdf.pages)
                except:
                    pages = 1  # Assume 1 page if can't read
            else:
                pages = 1
            
            total_pages += pages
        
        # Cost estimation (based on target of $8 per 10k pages)
        cost_per_page = 8.0 / 10000
        total_cost = total_pages * cost_per_page
        
        return {
            'total_documents': len(file_paths),
            'total_pages': total_pages,
            'estimated_cost_usd': total_cost,
            'cost_per_page': cost_per_page
        }
    
    def cleanup(self):
        """Cleanup resources"""
        if self.primary_engine:
            self.primary_engine.cleanup()
        if self.fallback_engine:
            self.fallback_engine.cleanup()
        
        logger.info("Pipeline cleanup completed")


class BatchProcessor:
    """Optimized batch processor for high-volume processing"""
    
    def __init__(self, pipeline: OCRPipeline):
        self.pipeline = pipeline
    
    def process_directory(self, directory: str, pattern: str = "*.*") -> List[Dict[str, Any]]:
        """Process all documents in a directory"""
        
        directory = Path(directory)
        file_paths = list(directory.glob(pattern))
        
        logger.info(f"Found {len(file_paths)} files in {directory}")
        
        return self.pipeline.process_batch_documents([str(f) for f in file_paths])
    
    def process_with_queue(self, file_paths: List[str], max_workers: int = 4) -> List[Dict[str, Any]]:
        """Process documents using a queue with multiple workers"""
        
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_path = {
                executor.submit(self.pipeline.process_document, path): path
                for path in file_paths
            }
            
            for future in as_completed(future_to_path):
                path = future_to_path[future]
                try:
                    result = future.result()
                    results.append({
                        'file_path': path,
                        'status': 'success',
                        'result': result
                    })
                except Exception as e:
                    logger.error(f"Failed to process {path}: {e}")
                    results.append({
                        'file_path': path,
                        'status': 'error',
                        'error': str(e)
                    })
        
        return results
