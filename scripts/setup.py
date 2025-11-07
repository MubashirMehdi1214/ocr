"""
Setup Script
Initialize the OCR Pipeline environment
"""

import os
import sys
from pathlib import Path
import subprocess
import platform


def create_directories():
    """Create necessary directories"""
    print("Creating directories...")
    
    directories = [
        'data/uploads',
        'data/outputs',
        'data/cache',
        'logs',
        'models',
        'examples'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"  ✓ Created {directory}")


def setup_environment():
    """Setup environment file"""
    print("\nSetting up environment...")
    
    env_file = Path('.env')
    env_example = Path('.env.example')
    
    if not env_file.exists() and env_example.exists():
        import shutil
        shutil.copy(env_example, env_file)
        print("  ✓ Created .env from .env.example")
        print("  ⚠ Please edit .env with your configuration")
    elif env_file.exists():
        print("  ✓ .env already exists")
    else:
        print("  ✗ .env.example not found")


def check_python_version():
    """Check Python version"""
    print("\nChecking Python version...")
    
    version = sys.version_info
    if version.major == 3 and version.minor >= 10:
        print(f"  ✓ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"  ✗ Python {version.major}.{version.minor}.{version.micro}")
        print("  ⚠ Python 3.10+ required")
        return False


def install_dependencies():
    """Install Python dependencies"""
    print("\nInstalling dependencies...")
    
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip'])
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
        print("  ✓ Dependencies installed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ✗ Failed to install dependencies: {e}")
        return False


def check_system_dependencies():
    """Check system dependencies"""
    print("\nChecking system dependencies...")
    
    system = platform.system()
    
    if system == "Linux":
        print("  Ubuntu/Debian:")
        print("    sudo apt-get install -y libgl1-mesa-glx libglib2.0-0 poppler-utils tesseract-ocr")
    elif system == "Darwin":
        print("  macOS:")
        print("    brew install poppler tesseract")
    elif system == "Windows":
        print("  Windows:")
        print("    Install Poppler: http://blog.alivate.com.au/poppler-windows/")
        print("    Install Tesseract: https://github.com/UB-Mannheim/tesseract/wiki")
    
    print("  ⚠ Please install system dependencies manually")


def check_gpu():
    """Check GPU availability"""
    print("\nChecking GPU...")
    
    try:
        import torch
        if torch.cuda.is_available():
            print(f"  ✓ GPU available: {torch.cuda.get_device_name(0)}")
            print(f"  ✓ CUDA version: {torch.version.cuda}")
            return True
        else:
            print("  ⚠ No GPU detected, will use CPU")
            return False
    except ImportError:
        print("  ⚠ PyTorch not installed yet")
        return False


def download_sample_files():
    """Download sample files for testing"""
    print("\nSample files...")
    print("  ⚠ Please add sample documents to the examples/ directory")
    print("    - invoice.pdf")
    print("    - id_card.jpg")
    print("    - receipt.png")


def verify_installation():
    """Verify installation"""
    print("\nVerifying installation...")
    
    try:
        import yaml
        import cv2
        import numpy
        from PIL import Image
        from fastapi import FastAPI
        
        print("  ✓ Core dependencies verified")
        return True
    except ImportError as e:
        print(f"  ✗ Missing dependency: {e}")
        return False


def main():
    print("="*60)
    print("OCR Pipeline Setup")
    print("="*60)
    
    # Check Python version
    if not check_python_version():
        print("\n⚠ Please upgrade Python to 3.10+")
        return
    
    # Create directories
    create_directories()
    
    # Setup environment
    setup_environment()
    
    # Check system dependencies
    check_system_dependencies()
    
    # Install Python dependencies
    install_dependencies()
    
    # Check GPU
    check_gpu()
    
    # Verify installation
    verify_installation()
    
    # Download samples
    download_sample_files()
    
    print("\n" + "="*60)
    print("Setup Complete!")
    print("="*60)
    print("\nNext steps:")
    print("  1. Edit .env with your configuration")
    print("  2. Add sample documents to examples/")
    print("  3. Run: python demo.py")
    print("  4. Start API: python run_api.py")
    print("\nFor more information, see README.md")


if __name__ == "__main__":
    main()
