#!/usr/bin/env python3
"""
Run script for Data Processor Application
"""

import sys
import os
import argparse

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

def check_dependencies():
    """Check if all required dependencies are installed"""
    required_packages = ['pandas', 'requests', 'openpyxl', 'xlrd']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"✗ {package}")
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        print("Please install requirements: pip install -r requirements.txt")
        return False
    
    print("\n✓ All dependencies are available")
    return True

def main():
    """Main run function with command line options"""
    parser = argparse.ArgumentParser(description='Data Processor Application')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--file', type=str, help='Pre-load a file on startup')
    parser.add_argument('--endpoint', type=str, help='Set API endpoint URL')
    
    args = parser.parse_args()
    
    print("=" * 50)
    print("Data Processor Application")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Import and run main application
    try:
        from main import main as app_main
        
        # Set environment variables if provided
        if args.file:
            os.environ['PRELOAD_FILE'] = args.file
        if args.endpoint:
            os.environ['PHP_ENDPOINT'] = args.endpoint
        if args.debug:
            os.environ['DEBUG_MODE'] = 'True'
            
        print("Starting application...")
        app_main()
        
    except Exception as e:
        print(f"Failed to start application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()