"""
SQLite database for storing application settings
"""

import sqlite3
import os
import json
from typing import Any, Dict, Optional

class SettingsDB:
    def __init__(self):
        # Get the app directory
        self.app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.db_path = os.path.join(self.app_dir, 'data_processor.db')
        self.init_database()
    
    def init_database(self):
        """Initialize the database and create tables if they don't exist"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create settings table for key-value pairs
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create column_widths table for remembering column sizes
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS column_widths (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_hash TEXT,
                    column_name TEXT,
                    width INTEGER,
                    UNIQUE(file_hash, column_name)
                )
            ''')
            
            # Create recent_files table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS recent_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT UNIQUE,
                    last_opened TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    open_count INTEGER DEFAULT 1
                )
            ''')
            
            conn.commit()
        except Exception as e:
            print(f"Database initialization error: {e}")
        finally:
            if conn:
                conn.close()
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get a setting value by key"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
            result = cursor.fetchone()
            
            if result:
                # Try to parse JSON, otherwise return as string
                try:
                    return json.loads(result[0])
                except:
                    return result[0]
            return default
        except Exception as e:
            print(f"Error getting setting {key}: {e}")
            return default
        finally:
            if conn:
                conn.close()
    
    def set_setting(self, key: str, value: Any) -> bool:
        """Set a setting value"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Convert to JSON for storage
            if not isinstance(value, str):
                value = json.dumps(value)
            
            cursor.execute('''
                INSERT INTO settings (key, value, updated_at) 
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(key) DO UPDATE SET 
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
            ''', (key, value))
            
            conn.commit()
            return True
        except Exception as e:
            print(f"Error setting {key}: {e}")
            return False
        finally:
            if conn:
                conn.close()
    
    def save_php_endpoint(self, url: str) -> bool:
        """Save the PHP endpoint URL"""
        return self.set_setting('php_endpoint', url)
    
    def get_php_endpoint(self) -> Optional[str]:
        """Get the saved PHP endpoint URL"""
        return self.get_setting('php_endpoint', 'http://localhost/process_data.php')
    
    def save_column_width(self, file_hash: str, column_name: str, width: int) -> bool:
        """Save column width for a specific file"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO column_widths (file_hash, column_name, width)
                VALUES (?, ?, ?)
                ON CONFLICT(file_hash, column_name) DO UPDATE SET
                    width = excluded.width
            ''', (file_hash, column_name, width))
            conn.commit()
            return True
        except Exception as e:
            print(f"Error saving column width: {e}")
            return False
        finally:
            if conn:
                conn.close()
    
    def get_column_widths(self, file_hash: str) -> Dict[str, int]:
        """Get all column widths for a specific file"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT column_name, width FROM column_widths WHERE file_hash = ?', (file_hash,))
            
            widths = {}
            for row in cursor.fetchall():
                widths[row[0]] = row[1]
            return widths
        except Exception as e:
            print(f"Error getting column widths: {e}")
            return {}
        finally:
            if conn:
                conn.close()
    
    def add_recent_file(self, file_path: str) -> bool:
        """Add a file to recent files list"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO recent_files (file_path, last_opened, open_count)
                VALUES (?, CURRENT_TIMESTAMP, 1)
                ON CONFLICT(file_path) DO UPDATE SET
                    last_opened = CURRENT_TIMESTAMP,
                    open_count = open_count + 1
            ''', (file_path,))
            conn.commit()
            return True
        except Exception as e:
            print(f"Error adding recent file: {e}")
            return False
        finally:
            if conn:
                conn.close()
    
    def get_recent_files(self, limit: int = 10) -> list:
        """Get recent files"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                SELECT file_path, last_opened, open_count 
                FROM recent_files 
                ORDER BY last_opened DESC 
                LIMIT ?
            ''', (limit,))
            
            files = []
            for row in cursor.fetchall():
                files.append({
                    'path': row[0],
                    'last_opened': row[1],
                    'open_count': row[2]
                })
            return files
        except Exception as e:
            print(f"Error getting recent files: {e}")
            return []
        finally:
            if conn:
                conn.close()
    
    def clear_recent_files(self) -> bool:
        """Clear all recent files"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM recent_files')
            conn.commit()
            return True
        except Exception as e:
            print(f"Error clearing recent files: {e}")
            return False
        finally:
            if conn:
                conn.close()