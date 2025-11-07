"""
Document Classification Module
Classifies documents and determines if OCR is needed
"""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from loguru import logger
import numpy as np


@dataclass
class ClassificationResult:
    """Classification result data structure"""
    document_type: str
    confidence: float
    requires_ocr: bool
    matched_keywords: List[str]
    template_id: Optional[int] = None


class DocumentClassifier:
    """Rule-based and hybrid document classifier"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.classification_config = config.get('classification', {})
        self.document_types = self.classification_config.get('document_types', [])
        self.confidence_threshold = self.classification_config.get('confidence_threshold', 0.75)
        
        # Build keyword index
        self.keyword_index = self._build_keyword_index()
        
        logger.info(f"Initialized classifier with {len(self.document_types)} document types")
    
    def _build_keyword_index(self) -> Dict[str, Dict]:
        """Build keyword index for fast lookup"""
        index = {}
        
        for doc_type in self.document_types:
            name = doc_type['name']
            index[name] = {
                'keywords': [kw.lower() for kw in doc_type.get('keywords', [])],
                'requires_ocr': doc_type.get('requires_ocr', True),
                'templates': doc_type.get('templates', 0)
            }
        
        return index
    
    def classify_from_text(self, text: str) -> ClassificationResult:
        """Classify document based on extracted text"""
        text_lower = text.lower()
        
        # Score each document type
        scores = {}
        matched_keywords = {}
        
        for doc_type, info in self.keyword_index.items():
            score = 0
            matches = []
            
            for keyword in info['keywords']:
                # Count occurrences
                count = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
                if count > 0:
                    score += count
                    matches.append(keyword)
            
            if score > 0:
                scores[doc_type] = score
                matched_keywords[doc_type] = matches
        
        # Determine best match
        if not scores:
            return ClassificationResult(
                document_type='unknown',
                confidence=0.0,
                requires_ocr=True,
                matched_keywords=[]
            )
        
        best_type = max(scores, key=scores.get)
        max_score = scores[best_type]
        
        # Calculate confidence (normalized by number of keywords)
        total_keywords = len(self.keyword_index[best_type]['keywords'])
        confidence = min(1.0, max_score / (total_keywords * 2))  # Normalize
        
        return ClassificationResult(
            document_type=best_type,
            confidence=confidence,
            requires_ocr=self.keyword_index[best_type]['requires_ocr'],
            matched_keywords=matched_keywords[best_type]
        )
    
    def classify_from_image(self, image: np.ndarray) -> ClassificationResult:
        """Classify document based on image features (visual classification)"""
        # This is a placeholder for ML-based visual classification
        # In production, you would use a CNN or Vision Transformer
        
        # For now, return unknown and require OCR
        return ClassificationResult(
            document_type='unknown',
            confidence=0.0,
            requires_ocr=True,
            matched_keywords=[]
        )
    
    def should_process(self, classification: ClassificationResult) -> bool:
        """Determine if document should be processed"""
        # Skip if confidence is too low
        if classification.confidence < self.confidence_threshold:
            return True  # Process anyway if uncertain
        
        # Skip if document type should be ignored
        if classification.document_type == 'ignore':
            return False
        
        return classification.requires_ocr
    
    def classify_batch(self, texts: List[str]) -> List[ClassificationResult]:
        """Classify multiple documents"""
        results = []
        for text in texts:
            results.append(self.classify_from_text(text))
        return results


class TemplateMatching:
    """Template matching for known document layouts"""
    
    def __init__(self, template_dir: str):
        self.template_dir = template_dir
        self.templates = {}
        self._load_templates()
    
    def _load_templates(self):
        """Load document templates"""
        # Placeholder for template loading
        # In production, load actual template images/features
        logger.info(f"Loading templates from {self.template_dir}")
        
        # Example template structure
        self.templates = {
            'invoice_template_1': {'features': [], 'type': 'invoice'},
            'invoice_template_2': {'features': [], 'type': 'invoice'},
            'invoice_template_3': {'features': [], 'type': 'invoice'},
            'invoice_template_4': {'features': [], 'type': 'invoice'},
            'invoice_template_5': {'features': [], 'type': 'invoice'},
            'id_card_template_1': {'features': [], 'type': 'identity_card'},
        }
    
    def match_template(self, image: np.ndarray) -> Tuple[Optional[str], float]:
        """Match image to known templates"""
        # Placeholder for actual template matching
        # Use feature extraction (SIFT, ORB) or deep learning embeddings
        
        best_match = None
        best_score = 0.0
        
        # In production, extract features and compare with templates
        # For now, return no match
        
        return best_match, best_score
    
    def get_template_type(self, template_id: str) -> str:
        """Get document type for a template"""
        template = self.templates.get(template_id)
        return template['type'] if template else 'unknown'


class HybridClassifier:
    """Hybrid classifier combining rule-based and ML approaches"""
    
    def __init__(self, config: Dict, template_dir: Optional[str] = None):
        self.rule_classifier = DocumentClassifier(config)
        self.template_matcher = TemplateMatching(template_dir) if template_dir else None
    
    def classify(self, image: np.ndarray, text: Optional[str] = None) -> ClassificationResult:
        """Classify using hybrid approach"""
        
        # 1. Try template matching first (fastest)
        if self.template_matcher:
            template_id, template_score = self.template_matcher.match_template(image)
            if template_score > 0.9:  # High confidence template match
                doc_type = self.template_matcher.get_template_type(template_id)
                return ClassificationResult(
                    document_type=doc_type,
                    confidence=template_score,
                    requires_ocr=True,
                    matched_keywords=[],
                    template_id=template_id
                )
        
        # 2. Use text-based classification if text available
        if text:
            return self.rule_classifier.classify_from_text(text)
        
        # 3. Fall back to image-based classification
        return self.rule_classifier.classify_from_image(image)
    
    def classify_with_ocr(self, image: np.ndarray, ocr_text: str) -> ClassificationResult:
        """Classify after OCR has been performed"""
        # Use both image and text information
        text_result = self.rule_classifier.classify_from_text(ocr_text)
        
        # Could combine with visual features for better accuracy
        return text_result


class SmartRouter:
    """Smart routing to optimize processing costs"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.cost_optimization = config.get('cost_optimization', {})
    
    def select_ocr_model(self, classification: ClassificationResult, image_size: Tuple[int, int]) -> str:
        """Select optimal OCR model based on document type and size"""
        
        # Simple documents can use lighter models
        if classification.document_type in ['receipt', 'simple_form']:
            return 'easyocr'  # Lighter model
        
        # Complex documents need more powerful models
        if classification.document_type in ['invoice', 'contract']:
            return 'paddleocr'  # More accurate
        
        # Identity cards need high accuracy
        if classification.document_type == 'identity_card':
            return 'paddleocr'
        
        # Default
        return 'paddleocr'
    
    def should_use_gpu(self, batch_size: int, image_sizes: List[Tuple[int, int]]) -> bool:
        """Determine if GPU should be used for this batch"""
        
        # Calculate total pixels
        total_pixels = sum(w * h for w, h in image_sizes)
        
        # Use GPU for large batches or high-resolution images
        if batch_size >= 4 or total_pixels > 10_000_000:
            return True
        
        return False
    
    def optimize_batch(self, images: List[np.ndarray], classifications: List[ClassificationResult]) -> Dict:
        """Optimize batch processing strategy"""
        
        # Group by document type
        groups = {}
        for i, (img, cls) in enumerate(zip(images, classifications)):
            doc_type = cls.document_type
            if doc_type not in groups:
                groups[doc_type] = []
            groups[doc_type].append((i, img, cls))
        
        # Create processing plan
        plan = {
            'groups': groups,
            'total_images': len(images),
            'estimated_cost': self._estimate_cost(images, classifications)
        }
        
        return plan
    
    def _estimate_cost(self, images: List[np.ndarray], classifications: List[ClassificationResult]) -> float:
        """Estimate processing cost"""
        
        # Simple cost model based on image size
        total_cost = 0.0
        
        for img in images:
            pixels = img.shape[0] * img.shape[1]
            # Cost per megapixel (arbitrary units)
            cost = pixels / 1_000_000 * 0.001
            total_cost += cost
        
        return total_cost
