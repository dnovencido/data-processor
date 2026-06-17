"""
Configuration settings
"""

class Config:
    APP_NAME = "Data Processor"
    APP_VERSION = "1.0.0"
    DEFAULT_PHP_ENDPOINT = "http://localhost/process_data.php"
    DEFAULT_WINDOW_WIDTH = 1000
    DEFAULT_WINDOW_HEIGHT = 700
    MAX_PREVIEW_ROWS = 50

current_config = Config