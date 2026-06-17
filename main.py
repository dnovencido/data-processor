#!/usr/bin/env python3
"""
Data Processor Application - Main Entry Point
"""

import tkinter as tk
import sys
import os

# Add the src directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, 'src')
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

try:
    from gui import DataProcessorGUI
    print("✓ Imports successful!")
except ImportError as e:
    print(f"✗ Import error: {e}")
    sys.exit(1)

def get_icon_path():
    """Get the icon path based on platform"""
    base_path = os.path.dirname(os.path.abspath(__file__))
    
    # Check for different icon formats based on platform
    if sys.platform == 'win32':
        icon_path = os.path.join(base_path, 'icon.ico')
    elif sys.platform == 'darwin':  # macOS
        icon_path = os.path.join(base_path, 'icon.icns')
        # macOS also supports .ico but .icns is preferred
        if not os.path.exists(icon_path):
            icon_path = os.path.join(base_path, 'icon.png')
    else:  # Linux
        icon_path = os.path.join(base_path, 'icon.png')
    
    return icon_path if os.path.exists(icon_path) else None

def main():
    """Main application entry point"""
    try:
        root = tk.Tk()
        
        # Set window title
        root.title("Data Processor v1.0.0")
        
        # Set icon
        icon_path = get_icon_path()
        if icon_path:
            try:
                # For Windows
                if sys.platform == 'win32':
                    root.iconbitmap(default=icon_path)
                else:
                    # For macOS and Linux
                    img = tk.PhotoImage(file=icon_path)
                    root.iconphoto(True, img)
            except Exception as e:
                print(f"Could not load icon: {e}")
        
        app = DataProcessorGUI(root)
        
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

if __name__ == "__main__":
    main()