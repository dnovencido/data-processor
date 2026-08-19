"""
Configuration settings for Data Processor Application
"""

class Config:
    # Application settings
    APP_NAME = "Data Processor"
    APP_VERSION = "1.0.0"
    APP_AUTHOR = "Data Processor Team"
    
    # Auth settings
    AUTH_ENDPOINT = "https://sris.tesda-ptcurdaneta.com/login_api.php"  # Your PHP login endpoint
    
    # Default settings
    DEFAULT_PHP_ENDPOINT = "https://sris.tesda-ptcurdaneta.com/process_data.php"
    DEFAULT_WINDOW_WIDTH = 1200
    DEFAULT_WINDOW_HEIGHT = 800
    
    # File settings
    SUPPORTED_FORMATS = ['.csv', '.xlsx', '.xls']
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
    
    # Progress settings
    PROGRESS_UPDATE_INTERVAL = 100
    CHUNK_SIZE = 100
    
    # PHP endpoint settings
    REQUEST_TIMEOUT = 30
    MAX_RETRIES = 3
    
    @classmethod
    def get_default_columns(cls):
        return [
            'email', 'id', 'username', 'phone', 'customer_id',
            'order_id', 'transaction_id', 'employee_id', 'product_id'
        ]

current_config = Config