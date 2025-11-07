"""
Benchmark Script for OCR Models
Compare performance of different OCR engines
"""

import time
import yaml
import json
import argparse
from pathlib import Path
from typing import List, Dict
import numpy as np
from loguru import logger

from src.core.ocr_engine import OCREngineFactory
from src.core.image_processor import ImageProcessor
import cv2


def load_test_images(directory: str) -> List[np.ndarray]:
    """Load test images from directory"""
    image_dir = Path(directory)
    images = []
    
    for ext in ['*.png', '*.jpg', '*.jpeg']:
        for img_path in image_dir.glob(ext):
            img = cv2.imread(str(img_path))
            if img is not None:
                images.append(img)
    
    logger.info(f"Loaded {len(images)} test images")
    return images


def benchmark_model(model_name: str, images: List[np.ndarray], config: Dict) -> Dict:
    """Benchmark a single model"""
    logger.info(f"Benchmarking {model_name}...")
    
    # Initialize engine
    engine = OCREngineFactory.create_engine(model_name, config)
    engine.initialize()
    
    results = {
        'model': model_name,
        'total_images': len(images),
        'times': [],
        'confidences': [],
        'errors': 0
    }
    
    # Process each image
    for idx, image in enumerate(images):
        try:
            start_time = time.time()
            result = engine.process_image(image)
            elapsed = time.time() - start_time
            
            results['times'].append(elapsed)
            results['confidences'].append(result.confidence)
            
            logger.debug(f"Image {idx+1}/{len(images)}: {elapsed:.2f}s, confidence: {result.confidence:.2f}")
            
        except Exception as e:
            logger.error(f"Error processing image {idx+1}: {e}")
            results['errors'] += 1
    
    # Calculate statistics
    if results['times']:
        results['avg_time'] = np.mean(results['times'])
        results['min_time'] = np.min(results['times'])
        results['max_time'] = np.max(results['times'])
        results['std_time'] = np.std(results['times'])
    
    if results['confidences']:
        results['avg_confidence'] = np.mean(results['confidences'])
        results['min_confidence'] = np.min(results['confidences'])
        results['max_confidence'] = np.max(results['confidences'])
    
    results['success_rate'] = (len(images) - results['errors']) / len(images)
    
    # Cleanup
    engine.cleanup()
    
    return results


def main():
    parser = argparse.ArgumentParser(description='Benchmark OCR models')
    parser.add_argument('--models', type=str, default='paddleocr,easyocr',
                       help='Comma-separated list of models to benchmark')
    parser.add_argument('--images', type=str, required=True,
                       help='Directory containing test images')
    parser.add_argument('--config', type=str, default='config.yaml',
                       help='Configuration file')
    parser.add_argument('--output', type=str, default='benchmark_results.json',
                       help='Output file for results')
    
    args = parser.parse_args()
    
    # Load configuration
    with open(args.config, 'r') as f:
        config = yaml.safe_load(f)
    
    # Load test images
    images = load_test_images(args.images)
    
    if not images:
        logger.error("No test images found!")
        return
    
    # Benchmark each model
    models = args.models.split(',')
    all_results = {}
    
    for model_name in models:
        model_name = model_name.strip()
        
        try:
            results = benchmark_model(model_name, images, config.get('models', {}))
            all_results[model_name] = results
            
            # Print summary
            print(f"\n{'='*60}")
            print(f"Model: {model_name}")
            print(f"{'='*60}")
            print(f"Average Time: {results.get('avg_time', 0):.3f}s")
            print(f"Min Time: {results.get('min_time', 0):.3f}s")
            print(f"Max Time: {results.get('max_time', 0):.3f}s")
            print(f"Std Dev: {results.get('std_time', 0):.3f}s")
            print(f"Average Confidence: {results.get('avg_confidence', 0):.3f}")
            print(f"Success Rate: {results.get('success_rate', 0):.1%}")
            print(f"Errors: {results.get('errors', 0)}")
            
        except Exception as e:
            logger.error(f"Failed to benchmark {model_name}: {e}")
    
    # Save results
    with open(args.output, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    logger.info(f"Results saved to {args.output}")
    
    # Print comparison
    if len(all_results) > 1:
        print(f"\n{'='*60}")
        print("COMPARISON")
        print(f"{'='*60}")
        print(f"{'Model':<15} {'Avg Time':<12} {'Confidence':<12} {'Success Rate':<12}")
        print("-" * 60)
        
        for model, results in all_results.items():
            print(f"{model:<15} {results.get('avg_time', 0):<12.3f} "
                  f"{results.get('avg_confidence', 0):<12.3f} "
                  f"{results.get('success_rate', 0):<12.1%}")


if __name__ == "__main__":
    main()
