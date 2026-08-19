#!/bin/bash
cd "$(dirname "$0")"
echo "Starting Data Processor Application..."
python3 run.py
read -p "Press Enter to close..."