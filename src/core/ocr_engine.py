"""
Multi-Model OCR Engine
Supports PaddleOCR, DeepSeekOCR, DocTR, and EasyOCR
"""

import os
import time
from typing import List, Dict, Any, Optional, Tuple
from abc import ABC, abstractmethod
from dataclasses import dataclass
from loguru import logger
import numpy as np
from PIL import Image
import cv2


@dataclass
class OCRResult:
    """OCR result data structure"""
    text: str
    confidence: float
    bounding_boxes: List[Tuple[int, int, int, int]]
    raw_output: Any
    processing_time: float
    model_used: str


class BaseOCREngine(ABC):
    """Abstract base class for OCR engines"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.model = None
        self.initialized = False
        
    @abstractmethod
    def initialize(self):
        """Initialize the OCR model"""
        pass
    
    @abstractmethod
    def process_image(self, image: np.ndarray) -> OCRResult:
        """Process a single image"""
        pass
    
    @abstractmethod
    def process_batch(self, images: List[np.ndarray]) -> List[OCRResult]:
        """Process a batch of images"""
        pass
    
    def cleanup(self):
        """Cleanup resources"""
        if self.model:
            del self.model
            self.model = None
        self.initialized = False


class PaddleOCREngine(BaseOCREngine):
    """PaddleOCR implementation - Fast and accurate"""
    
    def initialize(self):
        """Initialize PaddleOCR"""
        try:
            from paddleocr import PaddleOCR
            
            paddle_config = self.config.get('paddleocr', {})
            
            self.model = PaddleOCR(
                use_angle_cls=paddle_config.get('use_angle_cls', True),
                lang=paddle_config.get('lang', 'en'),
                use_gpu=paddle_config.get('use_gpu', True),
                det_model_dir=paddle_config.get('det_model_dir'),
                rec_model_dir=paddle_config.get('rec_model_dir'),
                cls_model_dir=paddle_config.get('cls_model_dir'),
                show_log=False
            )
            
            self.initialized = True
            logger.info("PaddleOCR initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize PaddleOCR: {e}")
            raise
    
    def process_image(self, image: np.ndarray) -> OCRResult:
        """Process single image with PaddleOCR"""
        if not self.initialized:
            self.initialize()
        
        start_time = time.time()
        
        try:
            result = self.model.ocr(image, cls=True)
            
            # Parse results
            text_lines = []
            bboxes = []
            confidences = []
            
            if result and result[0]:
                for line in result[0]:
                    bbox = line[0]
                    text_info = line[1]
                    text = text_info[0]
                    conf = text_info[1]
                    
                    text_lines.append(text)
                    confidences.append(conf)
                    
                    # Convert bbox to (x, y, w, h)
                    x_coords = [p[0] for p in bbox]
                    y_coords = [p[1] for p in bbox]
                    x, y = int(min(x_coords)), int(min(y_coords))
                    w = int(max(x_coords) - x)
                    h = int(max(y_coords) - y)
                    bboxes.append((x, y, w, h))
            
            full_text = "\n".join(text_lines)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=full_text,
                confidence=float(avg_confidence),
                bounding_boxes=bboxes,
                raw_output=result,
                processing_time=processing_time,
                model_used="paddleocr"
            )
            
        except Exception as e:
            logger.error(f"PaddleOCR processing error: {e}")
            raise
    
    def process_batch(self, images: List[np.ndarray]) -> List[OCRResult]:
        """Process batch of images"""
        results = []
        for image in images:
            results.append(self.process_image(image))
        return results


class DeepSeekOCREngine(BaseOCREngine):
    """DeepSeek OCR API implementation"""
    
    def initialize(self):
        """Initialize DeepSeek OCR client"""
        try:
            import requests
            self.session = requests.Session()
            
            deepseek_config = self.config.get('deepseek', {})
            self.api_key = deepseek_config.get('api_key') or os.getenv('DEEPSEEK_API_KEY')
            self.endpoint = deepseek_config.get('endpoint', 'https://api.deepseek.com/v1/ocr')
            self.model = deepseek_config.get('model', 'deepseek-ocr-v1')
            
            if not self.api_key:
                raise ValueError("DeepSeek API key not found")
            
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            })
            
            self.initialized = True
            logger.info("DeepSeek OCR initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize DeepSeek OCR: {e}")
            raise
    
    def process_image(self, image: np.ndarray) -> OCRResult:
        """Process image with DeepSeek API"""
        if not self.initialized:
            self.initialize()
        
        start_time = time.time()
        
        try:
            # Convert image to base64
            import base64
            from io import BytesIO
            
            pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            buffer = BytesIO()
            pil_image.save(buffer, format='PNG')
            img_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            # API request
            payload = {
                'model': self.model,
                'image': img_base64
            }
            
            response = self.session.post(self.endpoint, json=payload, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            
            # Parse response (adjust based on actual API response format)
            text = result.get('text', '')
            confidence = result.get('confidence', 0.0)
            bboxes = result.get('bounding_boxes', [])
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=text,
                confidence=confidence,
                bounding_boxes=bboxes,
                raw_output=result,
                processing_time=processing_time,
                model_used="deepseek"
            )
            
        except Exception as e:
            logger.error(f"DeepSeek OCR processing error: {e}")
            raise
    
    def process_batch(self, images: List[np.ndarray]) -> List[OCRResult]:
        """Process batch of images"""
        results = []
        for image in images:
            results.append(self.process_image(image))
        return results


class DocTROCREngine(BaseOCREngine):
    """DocTR (Document Text Recognition) implementation"""
    
    def initialize(self):
        """Initialize DocTR"""
        try:
            from doctr.models import ocr_predictor
            
            doctr_config = self.config.get('doctr', {})
            
            self.model = ocr_predictor(
                det_arch=doctr_config.get('det_arch', 'db_resnet50'),
                reco_arch=doctr_config.get('reco_arch', 'crnn_vgg16_bn'),
                pretrained=doctr_config.get('pretrained', True)
            )
            
            # Move to GPU if available
            if self.config.get('use_gpu', True):
                import torch
                if torch.cuda.is_available():
                    self.model = self.model.cuda()
            
            self.initialized = True
            logger.info("DocTR initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize DocTR: {e}")
            raise
    
    def process_image(self, image: np.ndarray) -> OCRResult:
        """Process image with DocTR"""
        if not self.initialized:
            self.initialize()
        
        start_time = time.time()
        
        try:
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Run OCR
            result = self.model([rgb_image])
            
            # Extract text and bounding boxes
            text_lines = []
            bboxes = []
            confidences = []
            
            for page in result.pages:
                for block in page.blocks:
                    for line in block.lines:
                        line_text = " ".join([word.value for word in line.words])
                        text_lines.append(line_text)
                        
                        # Get bounding box
                        geometry = line.geometry
                        h, w = image.shape[:2]
                        x = int(geometry[0][0] * w)
                        y = int(geometry[0][1] * h)
                        box_w = int((geometry[1][0] - geometry[0][0]) * w)
                        box_h = int((geometry[1][1] - geometry[0][1]) * h)
                        bboxes.append((x, y, box_w, box_h))
                        
                        # Average confidence of words in line
                        line_conf = np.mean([word.confidence for word in line.words])
                        confidences.append(line_conf)
            
            full_text = "\n".join(text_lines)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=full_text,
                confidence=float(avg_confidence),
                bounding_boxes=bboxes,
                raw_output=result,
                processing_time=processing_time,
                model_used="doctr"
            )
            
        except Exception as e:
            logger.error(f"DocTR processing error: {e}")
            raise
    
    def process_batch(self, images: List[np.ndarray]) -> List[OCRResult]:
        """Process batch of images"""
        if not self.initialized:
            self.initialize()
        
        start_time = time.time()
        
        try:
            # Convert all images to RGB
            rgb_images = [cv2.cvtColor(img, cv2.COLOR_BGR2RGB) for img in images]
            
            # Batch processing
            results = self.model(rgb_images)
            
            ocr_results = []
            for idx, result in enumerate(results.pages):
                text_lines = []
                bboxes = []
                confidences = []
                
                for block in result.blocks:
                    for line in block.lines:
                        line_text = " ".join([word.value for word in line.words])
                        text_lines.append(line_text)
                        
                        geometry = line.geometry
                        h, w = images[idx].shape[:2]
                        x = int(geometry[0][0] * w)
                        y = int(geometry[0][1] * h)
                        box_w = int((geometry[1][0] - geometry[0][0]) * w)
                        box_h = int((geometry[1][1] - geometry[0][1]) * h)
                        bboxes.append((x, y, box_w, box_h))
                        
                        line_conf = np.mean([word.confidence for word in line.words])
                        confidences.append(line_conf)
                
                full_text = "\n".join(text_lines)
                avg_confidence = np.mean(confidences) if confidences else 0.0
                
                ocr_results.append(OCRResult(
                    text=full_text,
                    confidence=float(avg_confidence),
                    bounding_boxes=bboxes,
                    raw_output=result,
                    processing_time=(time.time() - start_time) / len(images),
                    model_used="doctr"
                ))
            
            return ocr_results
            
        except Exception as e:
            logger.error(f"DocTR batch processing error: {e}")
            raise


class EasyOCREngine(BaseOCREngine):
    """EasyOCR implementation - Good fallback option"""
    
    def initialize(self):
        """Initialize EasyOCR"""
        try:
            import easyocr
            
            self.model = easyocr.Reader(
                ['en'],
                gpu=self.config.get('use_gpu', True),
                verbose=False
            )
            
            self.initialized = True
            logger.info("EasyOCR initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize EasyOCR: {e}")
            raise
    
    def process_image(self, image: np.ndarray) -> OCRResult:
        """Process image with EasyOCR"""
        if not self.initialized:
            self.initialize()
        
        start_time = time.time()
        
        try:
            result = self.model.readtext(image)
            
            text_lines = []
            bboxes = []
            confidences = []
            
            for detection in result:
                bbox, text, conf = detection
                text_lines.append(text)
                confidences.append(conf)
                
                # Convert bbox
                x_coords = [p[0] for p in bbox]
                y_coords = [p[1] for p in bbox]
                x, y = int(min(x_coords)), int(min(y_coords))
                w = int(max(x_coords) - x)
                h = int(max(y_coords) - y)
                bboxes.append((x, y, w, h))
            
            full_text = "\n".join(text_lines)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=full_text,
                confidence=float(avg_confidence),
                bounding_boxes=bboxes,
                raw_output=result,
                processing_time=processing_time,
                model_used="easyocr"
            )
            
        except Exception as e:
            logger.error(f"EasyOCR processing error: {e}")
            raise
    
    def process_batch(self, images: List[np.ndarray]) -> List[OCRResult]:
        """Process batch of images"""
        results = []
        for image in images:
            results.append(self.process_image(image))
        return results


class OCREngineFactory:
    """Factory for creating OCR engines"""
    
    _engines = {
        'paddleocr': PaddleOCREngine,
        'deepseek': DeepSeekOCREngine,
        'doctr': DocTROCREngine,
        'easyocr': EasyOCREngine
    }
    
    @classmethod
    def create_engine(cls, engine_type: str, config: Dict[str, Any]) -> BaseOCREngine:
        """Create an OCR engine instance"""
        engine_class = cls._engines.get(engine_type.lower())
        
        if not engine_class:
            raise ValueError(f"Unknown OCR engine type: {engine_type}")
        
        return engine_class(config)
    
    @classmethod
    def get_available_engines(cls) -> List[str]:
        """Get list of available engines"""
        return list(cls._engines.keys())
