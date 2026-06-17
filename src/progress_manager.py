"""
Progress Manager for tkinter
"""

import tkinter as tk
from tkinter import ttk

class ProgressManager:
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent)
        self.frame.pack(fill=tk.X, expand=True)
        
        self.bar = ttk.Progressbar(self.frame, orient=tk.HORIZONTAL, mode='determinate')
        self.bar.pack(fill=tk.X, expand=True, pady=(0, 2))
        
        info = ttk.Frame(self.frame)
        info.pack(fill=tk.X)
        
        self.status = ttk.Label(info, text="Ready")
        self.status.pack(side=tk.LEFT)
        
        self.percent = ttk.Label(info, text="0%", width=6)
        self.percent.pack(side=tk.RIGHT)
        
        self.current = 0
        self.maximum = 100
        self.running = False
    
    def start(self, maximum=100, text="Starting..."):
        """Start progress tracking"""
        self.running = True
        self.maximum = maximum
        self.current = 0
        self.bar['maximum'] = maximum
        self.bar['value'] = 0
        self.update_status(text)
        self.update_percent()
    
    def update(self, value, text=None):
        """Update progress value"""
        if not self.running:
            return
        self.current = min(value, self.maximum)
        self.bar['value'] = self.current
        if text:
            self.update_status(text)
        self.update_percent()
    
    def update_status(self, text):
        """Update status text only"""
        self.status.config(text=text)
    
    def update_percent(self):
        """Update percentage display"""
        if self.maximum > 0:
            pct = (self.current / self.maximum) * 100
            self.percent.config(text=f"{pct:.1f}%")
    
    def complete(self, text="Completed!"):
        """Mark task as completed"""
        self.running = False
        self.bar['value'] = self.maximum
        self.update_status(text)
        self.update_percent()
    
    def stop(self):
        """Stop progress tracking"""
        self.running = False
    
    def reset(self):
        """Reset progress bar to initial state"""
        self.stop()
        self.current = 0
        self.bar['value'] = 0
        self.update_status("Ready")
        self.update_percent()