"""
Utility functions for Data Processor Application
"""

import os
import pandas as pd
from typing import List, Dict, Any
from config1 import current_config as config

def validate_file(file_path: str) -> Dict[str, Any]:
    """
    Validate file before processing
    Returns dict with 'valid' boolean and 'message' string
    """
    if not os.path.exists(file_path):
        return {'valid': False, 'message': 'File does not exist'}
    
    if not os.path.isfile(file_path):
        return {'valid': False, 'message': 'Path is not a file'}
    
    # Check file size
    file_size = os.path.getsize(file_path)
    if file_size > config.MAX_FILE_SIZE:
        return {'valid': False, 'message': f'File too large ({file_size} bytes)'}
    
    # Check file extension
    file_ext = os.path.splitext(file_path)[1].lower()
    if file_ext not in config.SUPPORTED_FORMATS:
        return {'valid': False, 'message': f'Unsupported file format: {file_ext}'}
    
    return {'valid': True, 'message': 'File is valid'}

def get_file_info(file_path: str) -> Dict[str, Any]:
    """
    Get basic information about the file
    """
    try:
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path, nrows=0)  # Read only headers
        else:
            df = pd.read_excel(file_path, nrows=0)
        
        return {
            'columns': list(df.columns),
            'column_count': len(df.columns),
            'file_size': os.path.getsize(file_path),
            'file_type': os.path.splitext(file_path)[1].upper()
        }
    except Exception as e:
        return {'error': str(e)}

def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing invalid characters
    """
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename

def create_sample_data() -> pd.DataFrame:
    """
    Create sample data for testing
    """
    data = {
        'id': [1, 2, 3, 4, 5, 6],
        'name': ['John Doe', 'Jane Smith', 'Bob Johnson', 'John Doe', 'Alice Brown', 'Jane Smith'],
        'email': ['john@example.com', 'jane@example.com', 'bob@example.com', 
                 'john@example.com', 'alice@example.com', 'jane@example.com'],
        'department': ['IT', 'HR', 'Finance', 'IT', 'Marketing', 'HR'],
        'salary': [50000, 60000, 55000, 50000, 65000, 60000]
    }
    return pd.DataFrame(data)