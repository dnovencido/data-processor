#!/bin/bash
cd "$(dirname "$0")"
echo "Installing Data Processor Application..."

if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 not found. Install from python.org"
    exit 1
fi

echo "Installing dependencies..."
pip3 install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✓ Installation completed!"
    echo "Run: python3 run.py"
else
    echo "✗ Installation failed"
    exit 1
fi