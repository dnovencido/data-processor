"""
Session management for user authentication
"""

import os
import json
import hashlib

class Session:
    def __init__(self):
        self.session_file = os.path.join(os.path.expanduser('~'), '.dataprocessor_session')
        self.user_data = None
        self.load_session()
    
    def load_session(self):
        """Load saved session data"""
        try:
            if os.path.exists(self.session_file):
                with open(self.session_file, 'r') as f:
                    data = json.load(f)
                    if data.get('expires', 0) > time.time():
                        self.user_data = data.get('user')
        except:
            pass
    
    def save_session(self, user_data, duration=86400):  # 24 hours
        """Save session data"""
        try:
            with open(self.session_file, 'w') as f:
                json.dump({
                    'user': user_data,
                    'expires': time.time() + duration
                }, f)
        except:
            pass
    
    def clear_session(self):
        """Clear session data"""
        try:
            if os.path.exists(self.session_file):
                os.remove(self.session_file)
            self.user_data = None
        except:
            pass
    
    def is_authenticated(self):
        """Check if user is authenticated"""
        return self.user_data is not None
    
    def get_user(self):
        """Get current user data"""
        return self.user_data