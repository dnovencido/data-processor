"""
Login Window for Data Processor - macOS Compatible
"""

import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import hashlib
import os
import sys
import platform
from typing import Optional, Dict

class LoginWindow:
    def __init__(self, root, on_login_success):
        self.root = root
        self.on_login_success = on_login_success
        self.user_data = None
        self.email_placeholder = "Email"
        self.password_placeholder = "Password"
<<<<<<< HEAD
        self.icon_image = None  # Keep reference to prevent garbage collection
        
        # Remove default window decorations for custom title bar
        self.root.overrideredirect(True)
        self.root.geometry("400x520")
=======
        
        # Remove default window decorations for custom title bar
        self.root.overrideredirect(True)
        self.root.geometry("400x500")
>>>>>>> 4248f72954d4cb10fd334d17c4bb1ae2dc257019
        
        # Center the window
        self.center_window()
        
        # Set window background
        self.root.configure(bg='#2c3e50')
        
        # Setup the login UI
        self.setup_ui()
        
        # Make window draggable
        self.setup_dragging()
        
        # Set focus to email entry after window loads
        self.root.after(200, lambda: self.email_entry.focus_force())
    
    def center_window(self):
        """Center the window on screen"""
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - 200
<<<<<<< HEAD
        y = (self.root.winfo_screenheight() // 2) - 260
=======
        y = (self.root.winfo_screenheight() // 2) - 250
>>>>>>> 4248f72954d4cb10fd334d17c4bb1ae2dc257019
        self.root.geometry(f"+{x}+{y}")
    
    def setup_dragging(self):
        """Make the window draggable"""
        def start_drag(event):
            self._drag_data = {'x': event.x, 'y': event.y}
        
        def drag(event):
            if hasattr(self, '_drag_data'):
                x = self.root.winfo_x() + (event.x - self._drag_data['x'])
                y = self.root.winfo_y() + (event.y - self._drag_data['y'])
                self.root.geometry(f"+{x}+{y}")
        
        # Bind drag events to the header frame
        self.header_frame.bind('<Button-1>', start_drag)
        self.header_frame.bind('<B1-Motion>', drag)
        self.title_label.bind('<Button-1>', start_drag)
        self.title_label.bind('<B1-Motion>', drag)
    
<<<<<<< HEAD
    def get_base_path(self):
        """Get the base path for the application"""
        # If running as bundled app (PyInstaller)
        if getattr(sys, 'frozen', False):
            return sys._MEIPASS
        else:
            # Get the directory where this file (login.py) is located
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # Go up one level to the project root (since login.py is in src/)
            return os.path.dirname(current_dir)
    
    def load_icon_image(self):
        """Load the app icon image using Tkinter's PhotoImage (PNG, GIF, PPM)"""
        base_path = self.get_base_path()
        
        # Try multiple locations - looking in the root directory (where icon.png is)
        icon_paths = [
            # Root directory (where icon.png is located)
            os.path.join(base_path, 'icon.png'),
            os.path.join(base_path, 'logo.png'),
            os.path.join(base_path, 'assets', 'icon.png'),
            os.path.join(base_path, 'assets', 'logo.png'),
            os.path.join(base_path, 'assets', 'app_icon.png'),
            # Current directory (src/)
            os.path.join(base_path, 'src', 'icon.png'),
            os.path.join(base_path, 'src', 'logo.png'),
            # Relative paths (for development)
            'icon.png',
            'logo.png',
            'assets/icon.png',
            'assets/logo.png',
            '../icon.png',
            '../logo.png',
        ]
        
        for path in icon_paths:
            if os.path.exists(path):
                try:
                    # Use Tkinter's PhotoImage (supports PNG, GIF, PPM)
                    icon_image = tk.PhotoImage(file=path)
                    print(f"Loaded icon from: {path}")
                    return icon_image
                except Exception as e:
                    print(f"Error loading icon from {path}: {e}")
                    continue
        
        print("No icon image found. Using text fallback.")
        return None
    
=======
>>>>>>> 4248f72954d4cb10fd334d17c4bb1ae2dc257019
    def setup_ui(self):
        """Setup the login UI"""
        # Main container
        main_frame = tk.Frame(self.root, bg='#2c3e50', padx=40, pady=30)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Custom title bar
        self.header_frame = tk.Frame(main_frame, bg='#2c3e50', height=40)
<<<<<<< HEAD
        self.header_frame.pack(fill=tk.X, pady=(0, 10))
=======
        self.header_frame.pack(fill=tk.X, pady=(0, 20))
>>>>>>> 4248f72954d4cb10fd334d17c4bb1ae2dc257019
        self.header_frame.pack_propagate(False)
        
        # Title
        self.title_label = tk.Label(
            self.header_frame,
<<<<<<< HEAD
            text="TESDA-Data Processor",
            font=('Arial', 12, 'bold'),
=======
            text="Data Processor",
            font=('Arial', 16, 'bold'),
>>>>>>> 4248f72954d4cb10fd334d17c4bb1ae2dc257019
            fg='#ecf0f1',
            bg='#2c3e50'
        )
        self.title_label.pack(side=tk.LEFT)
        
        # Close button
        close_btn = tk.Label(
            self.header_frame,
            text="✕",
            font=('Arial', 14),
            fg='#ecf0f1',
            bg='#2c3e50',
            cursor='hand2'
        )
        close_btn.pack(side=tk.RIGHT)
        close_btn.bind('<Button-1>', lambda e: self.root.destroy())
        
<<<<<<< HEAD
        # App Icon - using image instead of text
        icon_image = self.load_icon_image()
        
        # Create a container frame for the icon with circular border
        icon_container = tk.Frame(main_frame, bg='#2c3e50')
        icon_container.pack(pady=(0, 15))
        
        if icon_image:
            # Try to resize the image if it's too large
            try:
                # Get image dimensions
                width = icon_image.width()
                height = icon_image.height()
                
                # If image is larger than 120x120, create a smaller version
                if width > 120 or height > 120:
                    # For PhotoImage, we need to create a new image with subsampling
                    # or use zoom/subtract to resize
                    if width > height:
                        ratio = 120 / width
                    else:
                        ratio = 120 / height
                    
                    new_width = int(width * ratio)
                    new_height = int(height * ratio)
                    
                    # Use subsample to reduce size (must be integer division)
                    subsample_x = max(1, int(width / new_width))
                    subsample_y = max(1, int(height / new_height))
                    
                    # Create a copy with subsampling
                    try:
                        icon_image = icon_image.subsample(subsample_x, subsample_y)
                    except:
                        # If subsample fails, use as is
                        pass
            except:
                # If any error occurs, use the image as is
                pass
            
            icon_label = tk.Label(
                icon_container,
                image=icon_image,
                bg='#2c3e50'
            )
            # Keep reference to prevent garbage collection
            icon_label.image = icon_image
            self.icon_image = icon_image
        else:
            # Fallback to text icon if no image found
            icon_label = tk.Label(
                icon_container,
                text="📊",
                font=('Arial', 64),
                bg='#2c3e50',
                fg='white'
            )
        
        icon_label.pack()
=======
        # App Icon
        icon_label = tk.Label(
            main_frame,
            text="📊",
            font=('Arial', 48),
            bg='#2c3e50'
        )
        icon_label.pack(pady=(0, 20))
>>>>>>> 4248f72954d4cb10fd334d17c4bb1ae2dc257019
        
        # Login title
        tk.Label(
            main_frame,
            text="Welcome Back",
            font=('Arial', 20, 'bold'),
            fg='#ecf0f1',
            bg='#2c3e50'
        ).pack()
        
        tk.Label(
            main_frame,
            text="Sign in to continue",
            font=('Arial', 10),
            fg='#95a5a6',
            bg='#2c3e50'
        ).pack(pady=(5, 20))
        
        # Email field
        email_frame = tk.Frame(main_frame, bg='#34495e', padx=15, pady=5)
        email_frame.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(
            email_frame,
            text="📧",
            font=('Arial', 12),
            bg='#34495e',
            fg='#ecf0f1'
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        self.email_var = tk.StringVar()
        self.email_var.set(self.email_placeholder)
        
        self.email_entry = tk.Entry(
            email_frame,
            font=('Arial', 11),
            bg='#34495e',
            fg='#95a5a6',
            insertbackground='#ecf0f1',
            relief=tk.FLAT,
            width=25,
            textvariable=self.email_var
        )
        self.email_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Bind events for email
        self.email_entry.bind('<FocusIn>', self.on_email_focus_in)
        self.email_entry.bind('<FocusOut>', self.on_email_focus_out)
        self.email_entry.bind('<Button-1>', self.on_email_click)
        self.email_entry.bind('<Return>', lambda e: self.password_entry.focus_set())
        
        # Password field
        password_frame = tk.Frame(main_frame, bg='#34495e', padx=15, pady=5)
        password_frame.pack(fill=tk.X, pady=(0, 20))
        
        tk.Label(
            password_frame,
            text="🔒",
            font=('Arial', 12),
            bg='#34495e',
            fg='#ecf0f1'
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        self.password_var = tk.StringVar()
        self.password_var.set(self.password_placeholder)
        
        self.password_entry = tk.Entry(
            password_frame,
            font=('Arial', 11),
            bg='#34495e',
            fg='#95a5a6',
            insertbackground='#ecf0f1',
            relief=tk.FLAT,
            show='',
            width=25,
            textvariable=self.password_var
        )
        self.password_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Bind events for password
        self.password_entry.bind('<FocusIn>', self.on_password_focus_in)
        self.password_entry.bind('<FocusOut>', self.on_password_focus_out)
        self.password_entry.bind('<Button-1>', self.on_password_click)
        self.password_entry.bind('<Return>', lambda e: self.login())
        
        # Login button
        self.login_btn = tk.Button(
            main_frame,
            text="SIGN IN",
            font=('Arial', 12, 'bold'),
            bg='#3498db',
            fg='white',
            relief=tk.FLAT,
            padx=20,
            pady=12,
            cursor='hand2',
            command=self.login
        )
        self.login_btn.pack(fill=tk.X, pady=(0, 15))
        self.login_btn.bind('<Enter>', lambda e: self.login_btn.configure(bg='#2980b9'))
        self.login_btn.bind('<Leave>', lambda e: self.login_btn.configure(bg='#3498db'))
        
        # Error message label
        self.error_label = tk.Label(
            main_frame,
            text="",
            font=('Arial', 9),
            fg='#e74c3c',
            bg='#2c3e50'
        )
        self.error_label.pack()
        
        # Status/Loading label
        self.status_label = tk.Label(
            main_frame,
            text="",
            font=('Arial', 9),
            fg='#95a5a6',
            bg='#2c3e50'
        )
        self.status_label.pack(pady=(5, 0))
    
    def on_email_click(self, event):
        """Handle click on email field"""
        if self.email_var.get() == self.email_placeholder:
            self.email_var.set("")
            self.email_entry.config(fg='#ecf0f1')
    
    def on_email_focus_in(self, event):
        """Handle email field focus in"""
        if self.email_var.get() == self.email_placeholder:
            self.email_var.set("")
            self.email_entry.config(fg='#ecf0f1')
    
    def on_email_focus_out(self, event):
        """Handle email field focus out"""
        if not self.email_var.get():
            self.email_var.set(self.email_placeholder)
            self.email_entry.config(fg='#95a5a6')
    
    def on_password_click(self, event):
        """Handle click on password field"""
        if self.password_var.get() == self.password_placeholder:
            self.password_var.set("")
            self.password_entry.config(show='•', fg='#ecf0f1')
    
    def on_password_focus_in(self, event):
        """Handle password field focus in"""
        if self.password_var.get() == self.password_placeholder:
            self.password_var.set("")
            self.password_entry.config(show='•', fg='#ecf0f1')
    
    def on_password_focus_out(self, event):
        """Handle password field focus out"""
        if not self.password_var.get():
            self.password_var.set(self.password_placeholder)
            self.password_entry.config(show='', fg='#95a5a6')
    
    def login(self):
        """Handle login attempt"""
        email = self.email_var.get().strip()
        password = self.password_var.get().strip()
        
        # Validate inputs
        if not email or email == self.email_placeholder:
            self.show_error("Please enter your email")
            return
        
        if not password or password == self.password_placeholder:
            self.show_error("Please enter your password")
            return
        
        self.show_status("Logging in...")
        self.login_btn.config(state='disabled')
        
        # Perform login in background
        self.root.after(100, lambda: self.perform_login(email, password))
    
    def perform_login(self, email, password):
        """Perform the actual login request"""
        try:
            from config import current_config as config
            
            # Get the auth endpoint from config
            auth_url = getattr(config, 'AUTH_ENDPOINT', 'http://localhost:9000/api/login.php')
            
            # Prepare login data
            login_data = {
                'email': email,
                'password': password
            }
            
            # Send login request
            response = requests.post(
                auth_url,
                json=login_data,
                timeout=10,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    self.user_data = result.get('user', {})
                    self.login_success()
                else:
                    self.show_error(result.get('message', 'Invalid email or password'))
            else:
                self.show_error(f'Server error: {response.status_code}')
                
        except requests.exceptions.ConnectionError:
            self.show_error('Cannot connect to server')
        except requests.exceptions.Timeout:
            self.show_error('Request timed out')
        except Exception as e:
            self.show_error(f'Login error: {str(e)}')
        
        self.login_btn.config(state='normal')
        self.hide_status()
    
    def login_success(self):
        """Handle successful login"""
        self.show_status("✓ Login successful!", is_success=True)
        self.root.after(500, self.close)
    
    def close(self):
        """Close the login window and proceed to main app"""
        self.root.destroy()
        if self.on_login_success and self.user_data:
            self.on_login_success(self.user_data)
    
    def show_error(self, message):
        """Show error message"""
        self.error_label.config(text=message, fg='#e74c3c')
    
    def show_status(self, message, is_success=False):
        """Show status message"""
        self.status_label.config(
            text=message,
            fg='#2ecc71' if is_success else '#95a5a6'
        )
    
    def hide_status(self):
        """Hide status message"""
        self.status_label.config(text='')