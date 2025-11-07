"""
API Testing Script
Test the OCR Pipeline API endpoints
"""

import requests
import json
import time
from pathlib import Path
import argparse


def test_health(base_url: str):
    """Test health endpoint"""
    print("\n" + "="*60)
    print("Testing Health Endpoint")
    print("="*60)
    
    response = requests.get(f"{base_url}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 200


def test_process_single(base_url: str, file_path: str):
    """Test single document processing"""
    print("\n" + "="*60)
    print("Testing Single Document Processing")
    print("="*60)
    
    with open(file_path, 'rb') as f:
        files = {'file': (Path(file_path).name, f, 'application/pdf')}
        
        start_time = time.time()
        response = requests.post(f"{base_url}/api/v1/process", files=files)
        elapsed = time.time() - start_time
    
    print(f"Status Code: {response.status_code}")
    print(f"Processing Time: {elapsed:.2f}s")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Document Type: {result.get('document_type')}")
        print(f"Server Processing Time: {result.get('processing_time', 0):.2f}s")
        print(f"\nExtracted Data:")
        print(json.dumps(result.get('extracted_data', {}), indent=2)[:500] + "...")
    else:
        print(f"Error: {response.text}")
    
    return response.status_code == 200


def test_batch_processing(base_url: str, file_paths: list):
    """Test batch processing"""
    print("\n" + "="*60)
    print("Testing Batch Processing")
    print("="*60)
    
    files = []
    for file_path in file_paths:
        files.append(('files', (Path(file_path).name, open(file_path, 'rb'), 'application/pdf')))
    
    start_time = time.time()
    response = requests.post(f"{base_url}/api/v1/batch", files=files)
    elapsed = time.time() - start_time
    
    # Close files
    for _, (_, f, _) in files:
        f.close()
    
    print(f"Status Code: {response.status_code}")
    print(f"Total Time: {elapsed:.2f}s")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Total Documents: {result.get('total_documents')}")
        print(f"Successful: {result.get('successful')}")
        print(f"Failed: {result.get('failed')}")
        print(f"Server Processing Time: {result.get('total_processing_time', 0):.2f}s")
    else:
        print(f"Error: {response.text}")
    
    return response.status_code == 200


def test_cost_estimation(base_url: str, file_paths: list):
    """Test cost estimation"""
    print("\n" + "="*60)
    print("Testing Cost Estimation")
    print("="*60)
    
    files = []
    for file_path in file_paths:
        files.append(('files', (Path(file_path).name, open(file_path, 'rb'), 'application/pdf')))
    
    response = requests.post(f"{base_url}/api/v1/estimate", files=files)
    
    # Close files
    for _, (_, f, _) in files:
        f.close()
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Total Documents: {result.get('total_documents')}")
        print(f"Total Pages: {result.get('total_pages')}")
        print(f"Estimated Cost: ${result.get('estimated_cost_usd', 0):.4f}")
        print(f"Cost per Page: ${result.get('cost_per_page', 0):.6f}")
    else:
        print(f"Error: {response.text}")
    
    return response.status_code == 200


def test_metrics(base_url: str):
    """Test metrics endpoint"""
    print("\n" + "="*60)
    print("Testing Metrics Endpoint")
    print("="*60)
    
    response = requests.get(f"{base_url}/api/v1/metrics")
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print(f"Metrics: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.text}")
    
    return response.status_code == 200


def test_models(base_url: str):
    """Test models endpoint"""
    print("\n" + "="*60)
    print("Testing Models Endpoint")
    print("="*60)
    
    response = requests.get(f"{base_url}/api/v1/models")
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print(f"Models: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.text}")
    
    return response.status_code == 200


def main():
    parser = argparse.ArgumentParser(description='Test OCR Pipeline API')
    parser.add_argument('--url', type=str, default='http://localhost:8000',
                       help='Base URL of the API')
    parser.add_argument('--file', type=str,
                       help='Single file to test')
    parser.add_argument('--files', type=str, nargs='+',
                       help='Multiple files for batch testing')
    parser.add_argument('--all', action='store_true',
                       help='Run all tests')
    
    args = parser.parse_args()
    
    base_url = args.url.rstrip('/')
    
    print("="*60)
    print("OCR Pipeline API Test Suite")
    print("="*60)
    print(f"Base URL: {base_url}")
    
    results = {}
    
    # Test health
    results['health'] = test_health(base_url)
    
    # Test models
    results['models'] = test_models(base_url)
    
    # Test metrics
    results['metrics'] = test_metrics(base_url)
    
    # Test single document processing
    if args.file:
        results['single_process'] = test_process_single(base_url, args.file)
    
    # Test batch processing
    if args.files:
        results['batch_process'] = test_batch_processing(base_url, args.files)
        results['cost_estimate'] = test_cost_estimation(base_url, args.files)
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name:<20} {status}")
    
    total = len(results)
    passed = sum(results.values())
    print(f"\nTotal: {passed}/{total} tests passed")


if __name__ == "__main__":
    main()
