"""
Run the OCR Pipeline API Server
"""

import os
import sys
from pathlib import Path
import yaml
from loguru import logger

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.utils.logger import setup_logging
from src.api.app import run_server


def main():
    """Main entry point"""
    
    # Setup logging
    setup_logging(log_level="INFO")
    
    # Load configuration
    config_path = Path("config.yaml")
    if not config_path.exists():
        logger.error("config.yaml not found!")
        sys.exit(1)
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Get API configuration
    api_config = config.get('api', {})
    host = api_config.get('host', '0.0.0.0')
    port = api_config.get('port', 8000)
    workers = api_config.get('workers', 4)
    
    # Check environment
    env_file = Path(".env")
    if not env_file.exists():
        logger.warning(".env file not found, using .env.example as template")
        logger.warning("Please create .env file with your configuration")
    
    # Create necessary directories
    Path("data/uploads").mkdir(parents=True, exist_ok=True)
    Path("data/outputs").mkdir(parents=True, exist_ok=True)
    Path("data/cache").mkdir(parents=True, exist_ok=True)
    Path("logs").mkdir(parents=True, exist_ok=True)
    Path("models").mkdir(parents=True, exist_ok=True)
    
    logger.info("="*80)
    logger.info("OCR PIPELINE API SERVER")
    logger.info("="*80)
    logger.info(f"Host: {host}")
    logger.info(f"Port: {port}")
    logger.info(f"Workers: {workers}")
    logger.info("="*80)
    logger.info(f"API Documentation: http://{host if host != '0.0.0.0' else 'localhost'}:{port}/docs")
    logger.info("="*80)
    
    # Run server
    try:
        run_server(host=host, port=port, workers=workers)
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
