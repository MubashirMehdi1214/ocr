"""
Demo Script for OCR Pipeline
Shows basic usage and capabilities
"""

import yaml
from pathlib import Path
from src.pipeline.orchestrator import OCRPipeline
from src.utils.logger import setup_logging
from loguru import logger
import json


def demo_single_document():
    """Demo: Process a single document"""
    logger.info("=== Demo: Single Document Processing ===")
    
    # Load configuration
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize pipeline
    pipeline = OCRPipeline(config)
    
    # Example: Process an invoice
    # Replace with your actual file path
    file_path = "examples/sample_invoice.pdf"
    
    if Path(file_path).exists():
        logger.info(f"Processing: {file_path}")
        result = pipeline.process_document(file_path)
        
        # Print results
        print("\n" + "="*80)
        print("PROCESSING RESULTS")
        print("="*80)
        print(json.dumps(result, indent=2))
        print("="*80 + "\n")
    else:
        logger.warning(f"Sample file not found: {file_path}")
        logger.info("Please place a sample invoice PDF in the examples/ directory")
    
    # Cleanup
    pipeline.cleanup()


def demo_batch_processing():
    """Demo: Process multiple documents"""
    logger.info("=== Demo: Batch Processing ===")
    
    # Load configuration
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize pipeline
    pipeline = OCRPipeline(config)
    
    # Example: Process directory of documents
    examples_dir = Path("examples")
    
    if examples_dir.exists():
        # Get all PDF and image files
        files = list(examples_dir.glob("*.pdf")) + \
                list(examples_dir.glob("*.png")) + \
                list(examples_dir.glob("*.jpg"))
        
        if files:
            logger.info(f"Processing {len(files)} documents")
            
            results = pipeline.process_batch_documents([str(f) for f in files])
            
            # Print summary
            print("\n" + "="*80)
            print("BATCH PROCESSING SUMMARY")
            print("="*80)
            
            successful = sum(1 for r in results if r['status'] == 'success')
            failed = len(results) - successful
            
            print(f"Total Documents: {len(results)}")
            print(f"Successful: {successful}")
            print(f"Failed: {failed}")
            print("="*80 + "\n")
            
            # Print individual results
            for result in results:
                print(f"\nFile: {result['file_path']}")
                print(f"Status: {result['status']}")
                if result['status'] == 'success':
                    metadata = result['result'].get('metadata', {})
                    print(f"Document Type: {metadata.get('document_type', 'unknown')}")
                    print(f"Processing Time: {metadata.get('processing_time', 0):.2f}s")
                else:
                    print(f"Error: {result.get('error', 'Unknown error')}")
        else:
            logger.warning("No files found in examples/ directory")
    else:
        logger.warning("examples/ directory not found")
        logger.info("Please create an examples/ directory with sample documents")
    
    # Cleanup
    pipeline.cleanup()


def demo_cost_estimation():
    """Demo: Estimate processing costs"""
    logger.info("=== Demo: Cost Estimation ===")
    
    # Load configuration
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize pipeline
    pipeline = OCRPipeline(config)
    
    # Example files
    examples_dir = Path("examples")
    
    if examples_dir.exists():
        files = list(examples_dir.glob("*.pdf")) + \
                list(examples_dir.glob("*.png")) + \
                list(examples_dir.glob("*.jpg"))
        
        if files:
            estimation = pipeline.estimate_cost([str(f) for f in files])
            
            print("\n" + "="*80)
            print("COST ESTIMATION")
            print("="*80)
            print(json.dumps(estimation, indent=2))
            print("="*80 + "\n")
        else:
            logger.warning("No files found for cost estimation")
    else:
        logger.warning("examples/ directory not found")
    
    # Cleanup
    pipeline.cleanup()


def demo_api_usage():
    """Demo: API usage examples"""
    logger.info("=== Demo: API Usage ===")
    
    print("\n" + "="*80)
    print("API USAGE EXAMPLES")
    print("="*80)
    
    print("\n1. Process a single document:")
    print("""
    curl -X POST "http://localhost:8000/api/v1/process" \\
         -H "Content-Type: multipart/form-data" \\
         -F "file=@invoice.pdf"
    """)
    
    print("\n2. Process multiple documents:")
    print("""
    curl -X POST "http://localhost:8000/api/v1/batch" \\
         -H "Content-Type: multipart/form-data" \\
         -F "files=@invoice1.pdf" \\
         -F "files=@invoice2.pdf" \\
         -F "files=@invoice3.pdf"
    """)
    
    print("\n3. Estimate costs:")
    print("""
    curl -X POST "http://localhost:8000/api/v1/estimate" \\
         -H "Content-Type: multipart/form-data" \\
         -F "files=@invoice.pdf"
    """)
    
    print("\n4. Check health:")
    print("""
    curl "http://localhost:8000/health"
    """)
    
    print("\n5. Get metrics:")
    print("""
    curl "http://localhost:8000/api/v1/metrics"
    """)
    
    print("\n" + "="*80 + "\n")


def main():
    """Main demo function"""
    # Setup logging
    setup_logging(log_level="INFO")
    
    print("\n" + "="*80)
    print("OCR PIPELINE DEMO")
    print("="*80 + "\n")
    
    # Run demos
    try:
        # Demo 1: Single document
        demo_single_document()
        
        # Demo 2: Batch processing
        demo_batch_processing()
        
        # Demo 3: Cost estimation
        demo_cost_estimation()
        
        # Demo 4: API usage
        demo_api_usage()
        
        print("\n" + "="*80)
        print("DEMO COMPLETED")
        print("="*80 + "\n")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        raise


if __name__ == "__main__":
    main()
