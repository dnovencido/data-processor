#!/usr/bin/env python3
"""
Data Processor Application - Main Entry Point with Login
"""

import tkinter as tk
import sys
import os
import platform

# Add the src directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, 'src')
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

try:
    from gui import DataProcessorGUI
    from login import LoginWindow
    from config import current_config as config
    print("✓ Imports successful!")
except ImportError as e:
    print(f"✗ Import error: {e}")
    print("Make sure all files are in the correct location")
    sys.exit(1)

def get_icon_path():
    """Get the icon path based on platform"""
    base_path = os.path.dirname(os.path.abspath(__file__))
    
    if sys.platform == 'win32':
        icon_path = os.path.join(base_path, 'icon.ico')
    elif sys.platform == 'darwin':
        icon_path = os.path.join(base_path, 'icon.icns')
        if not os.path.exists(icon_path):
            icon_path = os.path.join(base_path, 'icon.png')
    else:
        icon_path = os.path.join(base_path, 'icon.png')
    
    return icon_path if os.path.exists(icon_path) else None

def setup_macos_app_name():
    """Set the app name for macOS dock and menu bar"""
    if platform.system() == 'Darwin':
        try:
            import subprocess
            script = '''
            tell application "System Events"
                set processName to name of every process whose name contains "Python"
                repeat with proc in processName
                    set name of proc to "Data Processor"
                end repeat
            end tell
            '''
            subprocess.run(['osascript', '-e', script], capture_output=True)
        except:
            pass

def start_main_app(user_data):
    """Start the main application after successful login"""
    try:
        root = tk.Tk()
        
        # Set window title with user info
        if user_data and user_data.get('email'):
            root.title(f"Data Processor - {user_data.get('email')}")
        else:
            root.title("Data Processor")
        
        # Set icon
        icon_path = get_icon_path()
        if icon_path:
            try:
                if sys.platform == 'win32':
                    root.iconbitmap(default=icon_path)
                else:
                    img = tk.PhotoImage(file=icon_path)
                    root.iconphoto(True, img)
                    root._icon_image = img
            except Exception as e:
                print(f"Could not load icon: {e}")
        
        # Create main app with user data
        app = DataProcessorGUI(root, user_data)
        
        # Center the window
        root.update_idletasks()
        x = (root.winfo_screenwidth() // 2) - (root.winfo_width() // 2)
        y = (root.winfo_screenheight() // 2) - (root.winfo_height() // 2)
        root.geometry(f"+{x}+{y}")
        
        root.mainloop()
        
    except Exception as e:
        print(f"Failed to start application: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")

def main():
    """Main application entry point"""
    try:
        # Set macOS app name if needed
        if platform.system() == 'Darwin':
            setup_macos_app_name()
        
        # Show login window first
        login_root = tk.Tk()
        
        # Set login window icon
        icon_path = get_icon_path()
        if icon_path:
            try:
                if sys.platform == 'win32':
                    login_root.iconbitmap(default=icon_path)
                else:
                    img = tk.PhotoImage(file=icon_path)
                    login_root.iconphoto(True, img)
                    login_root._icon_image = img
            except Exception as e:
                print(f"Could not load icon: {e}")
        
        # Create login window
        login_app = LoginWindow(login_root, start_main_app)
        login_root.mainloop()
        
    except Exception as e:
        print(f"Failed to start application: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")
        sys.exit(1)

if __name__ == "__main__":
    main()