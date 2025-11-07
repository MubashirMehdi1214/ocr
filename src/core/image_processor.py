"""
Image Preprocessing and Optimization Module
Handles image enhancement, resizing, and batching for cost optimization
"""

import cv2
import numpy as np
from PIL import Image
from typing import List, Tuple, Optional
from dataclasses import dataclass
from loguru import logger
import io


@dataclass
class ProcessedImage:
    """Processed image data structure"""
    image: np.ndarray
    original_size: Tuple[int, int]
    processed_size: Tuple[int, int]
    compression_ratio: float
    preprocessing_applied: List[str]


class ImageProcessor:
    """Advanced image preprocessing for OCR optimization"""
    
    def __init__(self, config: dict):
        self.config = config
        self.preprocessing_config = config.get('image_preprocessing', {})
        self.max_dimension = self.preprocessing_config.get('resize_max_dimension', 1920)
        self.target_dpi = self.preprocessing_config.get('dpi', 300)
        self.compression_quality = config.get('optimization', {}).get('image_compression_quality', 85)
    
    def preprocess_image(self, image: np.ndarray) -> ProcessedImage:
        """Apply comprehensive preprocessing pipeline"""
        original_size = (image.shape[1], image.shape[0])
        applied_steps = []
        
        # 1. Resize if too large (cost optimization)
        if self.preprocessing_config.get('resize_max_dimension'):
            image = self._resize_image(image)
            applied_steps.append('resize')
        
        # 2. Convert to grayscale if needed
        if len(image.shape) == 3 and image.shape[2] == 3:
            # Keep color for now, but can convert if needed
            pass
        
        # 3. Denoise
        if self.preprocessing_config.get('denoise', True):
            image = self._denoise(image)
            applied_steps.append('denoise')
        
        # 4. Enhance contrast
        if self.preprocessing_config.get('enhance_contrast', True):
            image = self._enhance_contrast(image)
            applied_steps.append('contrast')
        
        # 5. Deskew
        if self.preprocessing_config.get('deskew', True):
            image = self._deskew(image)
            applied_steps.append('deskew')
        
        # 6. Binarization (optional, for specific document types)
        # image = self._adaptive_threshold(image)
        
        processed_size = (image.shape[1], image.shape[0])
        compression_ratio = (original_size[0] * original_size[1]) / (processed_size[0] * processed_size[1])
        
        return ProcessedImage(
            image=image,
            original_size=original_size,
            processed_size=processed_size,
            compression_ratio=compression_ratio,
            preprocessing_applied=applied_steps
        )
    
    def _resize_image(self, image: np.ndarray) -> np.ndarray:
        """Resize image while maintaining aspect ratio"""
        h, w = image.shape[:2]
        max_dim = max(h, w)
        
        if max_dim > self.max_dimension:
            scale = self.max_dimension / max_dim
            new_w = int(w * scale)
            new_h = int(h * scale)
            
            # Use high-quality interpolation
            image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
            logger.debug(f"Resized image from {w}x{h} to {new_w}x{new_h}")
        
        return image
    
    def _denoise(self, image: np.ndarray) -> np.ndarray:
        """Apply denoising filter"""
        try:
            # Non-local means denoising
            if len(image.shape) == 3:
                denoised = cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)
            else:
                denoised = cv2.fastNlMeansDenoising(image, None, 10, 7, 21)
            return denoised
        except Exception as e:
            logger.warning(f"Denoising failed: {e}")
            return image
    
    def _enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        """Enhance image contrast using CLAHE"""
        try:
            if len(image.shape) == 3:
                # Convert to LAB color space
                lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                
                # Apply CLAHE to L channel
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                l = clahe.apply(l)
                
                # Merge and convert back
                lab = cv2.merge([l, a, b])
                enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            else:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                enhanced = clahe.apply(image)
            
            return enhanced
        except Exception as e:
            logger.warning(f"Contrast enhancement failed: {e}")
            return image
    
    def _deskew(self, image: np.ndarray) -> np.ndarray:
        """Detect and correct skew angle"""
        try:
            # Convert to grayscale if needed
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
            
            # Apply threshold
            thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
            
            # Find coordinates of all white pixels
            coords = np.column_stack(np.where(thresh > 0))
            
            # Calculate rotation angle
            if len(coords) > 0:
                angle = cv2.minAreaRect(coords)[-1]
                
                # Correct angle
                if angle < -45:
                    angle = 90 + angle
                elif angle > 45:
                    angle = angle - 90
                
                # Only deskew if angle is significant
                if abs(angle) > 0.5:
                    (h, w) = image.shape[:2]
                    center = (w // 2, h // 2)
                    M = cv2.getRotationMatrix2D(center, angle, 1.0)
                    rotated = cv2.warpAffine(
                        image, M, (w, h),
                        flags=cv2.INTER_CUBIC,
                        borderMode=cv2.BORDER_REPLICATE
                    )
                    logger.debug(f"Deskewed image by {angle:.2f} degrees")
                    return rotated
            
            return image
        except Exception as e:
            logger.warning(f"Deskewing failed: {e}")
            return image
    
    def _adaptive_threshold(self, image: np.ndarray) -> np.ndarray:
        """Apply adaptive thresholding for binarization"""
        try:
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            binary = cv2.adaptiveThreshold(
                gray, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                11, 2
            )
            
            return binary
        except Exception as e:
            logger.warning(f"Adaptive thresholding failed: {e}")
            return image
    
    def compress_image(self, image: np.ndarray) -> bytes:
        """Compress image for storage/transmission"""
        try:
            # Convert to PIL Image
            if len(image.shape) == 3:
                pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            else:
                pil_image = Image.fromarray(image)
            
            # Compress
            buffer = io.BytesIO()
            pil_image.save(buffer, format='JPEG', quality=self.compression_quality, optimize=True)
            compressed = buffer.getvalue()
            
            compression_ratio = len(compressed) / (image.shape[0] * image.shape[1] * image.shape[2] if len(image.shape) == 3 else 1)
            logger.debug(f"Compressed image to {len(compressed)} bytes (ratio: {compression_ratio:.2f})")
            
            return compressed
        except Exception as e:
            logger.error(f"Image compression failed: {e}")
            raise
    
    def create_batches(self, images: List[np.ndarray], batch_size: int) -> List[List[np.ndarray]]:
        """Create optimized batches for processing"""
        batches = []
        
        for i in range(0, len(images), batch_size):
            batch = images[i:i + batch_size]
            batches.append(batch)
        
        logger.info(f"Created {len(batches)} batches from {len(images)} images")
        return batches
    
    def estimate_processing_cost(self, image: np.ndarray) -> float:
        """Estimate GPU cost for processing this image"""
        # Simple heuristic based on image size
        pixels = image.shape[0] * image.shape[1]
        
        # Baseline: 1920x1080 image = 1 unit
        baseline_pixels = 1920 * 1080
        cost_units = pixels / baseline_pixels
        
        return cost_units
    
    def optimize_for_ocr(self, image: np.ndarray, document_type: str = 'invoice') -> np.ndarray:
        """Apply document-type-specific optimizations"""
        if document_type == 'invoice':
            # Invoices benefit from high contrast and denoising
            image = self._enhance_contrast(image)
            image = self._denoise(image)
        
        elif document_type == 'identity_card':
            # ID cards need careful handling to preserve photo quality
            image = self._enhance_contrast(image)
            # Skip aggressive denoising
        
        elif document_type == 'receipt':
            # Receipts often have low quality, need more processing
            image = self._enhance_contrast(image)
            image = self._denoise(image)
            # May need binarization
            image = self._adaptive_threshold(image)
        
        return image


class PDFProcessor:
    """Handle PDF to image conversion"""
    
    def __init__(self, dpi: int = 300):
        self.dpi = dpi
    
    def pdf_to_images(self, pdf_path: str) -> List[np.ndarray]:
        """Convert PDF pages to images"""
        try:
            from pdf2image import convert_from_path
            
            # Convert PDF to images
            pil_images = convert_from_path(pdf_path, dpi=self.dpi)
            
            # Convert to numpy arrays
            images = []
            for pil_img in pil_images:
                img_array = np.array(pil_img)
                # Convert RGB to BGR for OpenCV
                if len(img_array.shape) == 3:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                images.append(img_array)
            
            logger.info(f"Converted PDF to {len(images)} images")
            return images
            
        except Exception as e:
            logger.error(f"PDF conversion failed: {e}")
            raise
    
    def images_to_pdf(self, images: List[np.ndarray], output_path: str):
        """Convert images to PDF"""
        try:
            import img2pdf
            
            # Convert numpy arrays to PIL Images
            pil_images = []
            for img in images:
                if len(img.shape) == 3:
                    pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                else:
                    pil_img = Image.fromarray(img)
                pil_images.append(pil_img)
            
            # Save as PDF
            with open(output_path, "wb") as f:
                f.write(img2pdf.convert([img for img in pil_images]))
            
            logger.info(f"Saved {len(images)} images to PDF: {output_path}")
            
        except Exception as e:
            logger.error(f"PDF creation failed: {e}")
            raise
