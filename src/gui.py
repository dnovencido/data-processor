"""
Main GUI application for Data Processor
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import time
import os
import json
import hashlib
import pandas as pd
import traceback
import sys
from typing import Tuple, List

# Import local modules
from processor import DataProcessor
from progress_manager import ProgressManager
from settings_db import SettingsDB

class DataProcessorGUI:
    def __init__(self, root, user_data=None):
        self.root = root
        self.user_data = user_data or {}
        
        # Set window title with user info
        if self.user_data.get('email'):
            self.root.title(f"Data Processor - {self.user_data.get('email')}")
        else:
            self.root.title("Data Processor")
            
        self.root.geometry("1200x800")
        
        # Minimum window size
        self.root.minsize(900, 600)
        
        # Center the window on screen
        self.center_window()
        
        # Initialize settings database
        self.settings_db = SettingsDB()
        
        self.data_processor = DataProcessor(progress_callback=self._handle_progress)
        self.file_info = {}
        self.column_widths = {}
        self.column_display_names = {}
        self.column_reverse_lookup = {}
        self.raw_columns = []
        self.current_file_hash = None
        self.preview_rows_limit = 100
        
        # Multi-column selection
        self.selected_columns = []
        
        # Target table selection
        self.target_table = tk.StringVar(value="egace")
        
        # PHP Settings - Load saved endpoint
        saved_endpoint = self.settings_db.get_php_endpoint()
        self.php_endpoint = tk.StringVar(value=saved_endpoint)
        
        # Flag to prevent multiple logout attempts
        self._is_logging_out = False
        
        self.setup_gui()
        
        # Log user info
        if self.user_data.get('email'):
            self.log(f"✓ Welcome {self.user_data.get('fullname', self.user_data.get('email'))}!")
            if self.user_data.get('role'):
                self.log(f"✓ Role: {self.user_data.get('role')}")
            self.log(f"✓ Logged in as: {self.user_data.get('email')}")
            if self.user_data.get('id'):
                self.log(f"✓ User ID: {self.user_data.get('id')}")
        else:
            self.log("✓ Welcome to Data Processor")
        
        # Handle window close event
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def center_window(self):
        """Center the window on the screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def on_closing(self):
        """Handle window close event"""
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            self.root.quit()
            self.root.destroy()
            os._exit(0)
    
    def _handle_progress(self, value: int, message: str):
        """Handle progress updates"""
        self.root.after(0, self.progress_manager.update, value, message)
    
    def get_file_hash(self, file_path: str) -> str:
        """Generate a hash for a file path to use as identifier"""
        return hashlib.md5(file_path.encode()).hexdigest()
    
    def save_column_widths(self):
        """Save current column widths to database"""
        if self.current_file_hash and self.column_widths:
            for col_name, width in self.column_widths.items():
                self.settings_db.save_column_width(self.current_file_hash, col_name, width)
    
    def load_column_widths(self, file_path: str):
        """Load saved column widths for a file"""
        self.current_file_hash = self.get_file_hash(file_path)
        return self.settings_db.get_column_widths(self.current_file_hash)
    
    def validate_file_for_table(self, df: pd.DataFrame, target_table: str) -> Tuple[bool, str, List[str]]:
        """Validate if the file columns match the expected structure for the selected table"""
        expected_columns = {
            'records': [
                'Region', 'Province', 'Congressional District', 'Municipality City',
                'Name of Provider', 'Complete Address', 'Type of Provider', 'Classification of Provider',
                'Industry Sector of Qualification', 'TVET Program Registration Status', 
                'Qualification Program Title', 'Cluster', 'CTPR', 'Training Calendar Code',
                'Delivery Mode', 'Last Name', 'First Name', 'Middle Name', 'Extension Name',
                'ULI', 'Contact Number', 'E mail Address', 'Street No and Street address',
                'Barangay', 'Municipality City_2', 'District', 'Province_2', 'Sex',
                'Date of Birth', 'Age', 'Civil Status', 'Highest Grade Completed', 'Nationality',
                'Classification of Clients', 'Training Status', 'Type of Scholarships', 'Voucher Number',
                'Date Started', 'Date Finished', 'Date Assessed', 'Assessment Results',
                'Employment Status Before the Training', 'Date Of Employment', 'Occupation',
                'Name of Employer', 'Address', 'Classification', 'Salary'
            ],
            'assessment_certificates': [
                'Region', 'Province', 'Reference Number', 'Learner ID', 'Last Name', 'First Name',
                'Middle Name', 'MI', 'Ext name', 'Date of Birth', 'Client Type', 'Address',
                'Contact No', 'Sex', 'Educational Attainment', 'Training Completed',
                'Institution/School', 'Company', 'Date Of Application', 'Date Of Assessment',
                'Assessment Center', 'Assessor\'s Name\'', 'Assessor\'s Accreditation Numner\'',
                'Sector', 'Type Of Certificate', 'NC Title', 'COC Title', 'Assessment Result',
                'Certificate_Number', 'Date Of Certificate', 'Valid Until'
            ]
        }
        
        if target_table == 'egace':
            expected = expected_columns['records']
        else:
            expected = expected_columns['assessment_certificates']
        
        actual_columns = list(df.columns)
        
        missing_columns = []
        for col in expected:
            found = False
            for actual in actual_columns:
                if actual.lower() == col.lower():
                    found = True
                    break
            if not found:
                missing_columns.append(col)
        
        required_percentage = 0.6
        required_count = int(len(expected) * required_percentage)
        
        if len(expected) - len(missing_columns) >= required_count:
            return True, "File validated", missing_columns
        else:
            return False, "File does not match table structure", missing_columns
    
    def show_mismatch_warning(self, target_table, missing_columns, callback=None):
        """Show warning dialog for table mismatch"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Table Mismatch Warning")
        dialog.geometry("600x450")
        dialog.transient(self.root)
        dialog.grab_set()
        
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        warning_frame = ttk.Frame(main_frame)
        warning_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(warning_frame, text="⚠️", font=('Arial', 24)).pack(side=tk.LEFT, padx=(0, 10))
        
        warning_text = f"The loaded file does not match the selected {target_table} table structure.\n\n"
        warning_text += f"Missing {len(missing_columns)} expected columns.\n\n"
        warning_text += "Do you want to continue anyway?"
        
        ttk.Label(warning_frame, text=warning_text, wraplength=450, justify=tk.LEFT).pack(side=tk.LEFT)
        
        missing_frame = ttk.LabelFrame(main_frame, text="Missing Columns", padding="10")
        missing_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        text_widget = scrolledtext.ScrolledText(missing_frame, height=8, wrap=tk.WORD)
        text_widget.pack(fill=tk.BOTH, expand=True)
        
        for col in missing_columns[:20]:
            text_widget.insert(tk.END, f"• {col}\n")
        if len(missing_columns) > 20:
            text_widget.insert(tk.END, f"\n... and {len(missing_columns) - 20} more columns\n")
        
        text_widget.config(state=tk.DISABLED)
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X)
        
        def on_continue():
            dialog.destroy()
            if callback:
                callback()
        
        def on_cancel():
            dialog.destroy()
        
        ttk.Button(btn_frame, text="Continue Anyway", command=on_continue).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="Cancel", command=on_cancel).pack(side=tk.LEFT)
    
    def validate_current_file(self):
        """Validate current file against selected table"""
        if self.data_processor.dataframe is None:
            messagebox.showerror("Error", "No file loaded")
            return
        
        target_table = self.target_table.get()
        is_valid, message, missing_columns = self.validate_file_for_table(
            self.data_processor.dataframe,
            target_table
        )
        
        if is_valid:
            messagebox.showinfo("Validation Passed", 
                f"✓ File validated for {self.table_var.get()} table!\n\n"
                f"Compatible columns: {len(self.data_processor.dataframe.columns)} found.\n"
                f"Missing columns: {len(missing_columns)}")
            self.log(f"✓ File validation passed for {self.table_var.get()} table")
        else:
            details = f"Missing {len(missing_columns)} expected columns:\n\n"
            for col in missing_columns[:15]:
                details += f"• {col}\n"
            if len(missing_columns) > 15:
                details += f"\n... and {len(missing_columns) - 15} more"
            
            self.show_debug_info("Validation Failed", message, details)
            self.log(f"✗ File validation failed for {self.table_var.get()} table")
    
    def show_debug_info(self, title, message, details=None):
        """Show debug information dialog"""
        debug_window = tk.Toplevel(self.root)
        debug_window.title(f"Info - {title}")
        debug_window.geometry("700x500")
        debug_window.transient(self.root)
        
        main_frame = ttk.Frame(debug_window, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text=message, font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 10))
        
        if details:
            ttk.Label(main_frame, text="Details:", font=('Arial', 9, 'bold')).pack(anchor=tk.W, pady=(10, 5))
            text_widget = scrolledtext.ScrolledText(main_frame, wrap=tk.WORD, height=20)
            text_widget.pack(fill=tk.BOTH, expand=True)
            text_widget.insert(tk.END, details)
            text_widget.config(state=tk.DISABLED)
        
        ttk.Button(main_frame, text="Close", command=debug_window.destroy).pack(pady=10)
    
    def setup_gui(self):
        # Main container
        main = ttk.Frame(self.root, padding="10")
        main.pack(fill=tk.BOTH, expand=True)
        
        # ===== TOP BAR WITH USER INFO AND LOGOUT =====
        top_bar = ttk.Frame(main)
        top_bar.pack(fill=tk.X, pady=(0, 10))
        
        # User info on the left
        user_frame = ttk.Frame(top_bar)
        user_frame.pack(side=tk.LEFT)
        
        if self.user_data.get('email'):
            user_text = f"👤 {self.user_data.get('fullname', self.user_data.get('email'))}"
            if self.user_data.get('role'):
                user_text += f" ({self.user_data.get('role')})"
            ttk.Label(user_frame, text=user_text, font=('Arial', 10, 'bold')).pack(side=tk.LEFT)
        
        # Logout button on the right
        logout_frame = ttk.Frame(top_bar)
        logout_frame.pack(side=tk.RIGHT)
        
        logout_btn = ttk.Button(logout_frame, text="🚪 Logout", command=self.logout, width=12)
        logout_btn.pack(side=tk.RIGHT)
        
        # Separator line
        ttk.Separator(main, orient='horizontal').pack(fill=tk.X, pady=(0, 10))
        
        # Create notebook for tabs
        notebook = ttk.Notebook(main)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # Main tab with scrollbar
        main_tab = ttk.Frame(notebook)
        notebook.add(main_tab, text="Data Processing")
        self.setup_main_tab(main_tab)
        
        # Settings tab
        settings_tab = ttk.Frame(notebook)
        notebook.add(settings_tab, text="Settings")
        self.setup_settings_tab(settings_tab)
        
        # Recent Files tab
        recent_tab = ttk.Frame(notebook)
        notebook.add(recent_tab, text="Recent Files")
        self.setup_recent_tab(recent_tab)
    
    def logout(self):
        """Logout and return to login screen"""
        if self._is_logging_out:
            return
        
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            self._is_logging_out = True
            
            # Close all child windows
            for window in self.root.winfo_children():
                if isinstance(window, tk.Toplevel):
                    window.destroy()
            
            self.user_data = {}
            self.root.quit()
            self.root.destroy()
            
            try:
                import subprocess
                subprocess.Popen([sys.executable, "main.py"])
                sys.exit(0)
            except Exception as e:
                try:
                    from login import LoginWindow
                    new_root = tk.Tk()
                    new_root.iconbitmap(default='')
                    login_app = LoginWindow(new_root)
                    new_root.mainloop()
                except ImportError:
                    print("Login module not found. Please restart the application.")
                    sys.exit(0)
    
    def setup_main_tab(self, parent):
        """Setup the main processing tab with scrollbar"""
        
        # Create a canvas with scrollbar for the main tab
        main_container = ttk.Frame(parent)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas and scrollbar
        canvas = tk.Canvas(main_container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        
        # Create scrollable frame
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        # Create window in canvas
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=canvas.winfo_width())
        
        # Configure canvas scrolling
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar - scrollbar only shows when needed
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind canvas resize to update window width
        def _on_canvas_configure(event):
            canvas.itemconfig(1, width=event.width)
        
        canvas.bind('<Configure>', _on_canvas_configure)
        
        # Bind mouse wheel for scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        def _on_mousewheel_shift(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        canvas.bind_all("<Shift-MouseWheel>", _on_mousewheel_shift)
        
        # Store canvas reference for cleanup
        self.main_canvas = canvas
        
        # ===== CONTENT IN SCROLLABLE FRAME =====
        content = scrollable_frame
        
        # File section
        file_frame = ttk.LabelFrame(content, text="File Selection", padding="10")
        file_frame.pack(fill=tk.X, pady=(0, 10))
        
        file_row = ttk.Frame(file_frame)
        file_row.pack(fill=tk.X)
        
        ttk.Label(file_row, text="File:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.file_path = tk.StringVar()
        file_entry = ttk.Entry(file_row, textvariable=self.file_path)
        file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        browse_btn = ttk.Button(file_row, text="Browse", command=self.browse_file, width=10)
        browse_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        load_btn = ttk.Button(file_row, text="Load", command=self.load_file, width=10)
        load_btn.pack(side=tk.LEFT)
        
        # File info
        self.info_label = ttk.Label(file_frame, text="No file loaded", wraplength=800)
        self.info_label.pack(fill=tk.X, pady=(10, 0))
        
        # Target Table Selection
        table_frame = ttk.LabelFrame(content, text="Target Repository", padding="10")
        table_frame.pack(fill=tk.X, pady=(0, 10))
        
        table_row = ttk.Frame(table_frame)
        table_row.pack(fill=tk.X)
        
        ttk.Label(table_row, text="Select Destination:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.table_var = tk.StringVar(value="EGACE")
        
        ttk.Radiobutton(table_row, text="EGACE", variable=self.table_var, 
                    value="EGACE", command=self.on_table_selected).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(table_row, text="Assessment Certificates", variable=self.table_var, 
                    value="Assessment Certificates", command=self.on_table_selected).pack(side=tk.LEFT)
        
        ttk.Button(table_row, text="Validate File", command=self.validate_current_file).pack(side=tk.LEFT, padx=(10, 0))
        
        self.table_desc_label = ttk.Label(table_frame, text="EGACE (Evaluation, Graduation, and Certification of Education) records - Saves to 'records' table", 
                                        foreground='gray', wraplength=800)
        self.table_desc_label.pack(anchor=tk.W, pady=(5, 0))
        
        # API Endpoint section
        php_frame = ttk.LabelFrame(content, text="API Endpoint", padding="10")
        php_frame.pack(fill=tk.X, pady=(0, 10))
        
        php_row = ttk.Frame(php_frame)
        php_row.pack(fill=tk.X)
        
        ttk.Label(php_row, text="URL:").pack(side=tk.LEFT, padx=(0, 5))
        self.php_entry = ttk.Entry(php_row, textvariable=self.php_endpoint)
        self.php_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(php_row, text="Test", command=self.test_php_endpoint).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(php_row, text="Save", command=self.save_php_endpoint).pack(side=tk.LEFT)
        
        # Multi-column selection section
        col_frame = ttk.LabelFrame(content, text="Duplicate Detection - Select Columns", padding="10")
        col_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Use a two-column grid layout for better space utilization
        listbox_frame = ttk.Frame(col_frame)
        listbox_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Left side - Available columns
        left_frame = ttk.Frame(listbox_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        ttk.Label(left_frame, text="Available Columns:").pack(anchor=tk.W)
        
        list_container = ttk.Frame(left_frame)
        list_container.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        
        scrollbar_list = ttk.Scrollbar(list_container)
        scrollbar_list.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.column_listbox = tk.Listbox(list_container, selectmode=tk.MULTIPLE, 
                                        yscrollcommand=scrollbar_list.set, height=6)
        self.column_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar_list.config(command=self.column_listbox.yview)
        
        # Center buttons
        button_frame = ttk.Frame(listbox_frame)
        button_frame.pack(side=tk.LEFT, padx=(10, 10), fill=tk.Y)
        
        ttk.Button(button_frame, text="Add →", command=self.add_selected_columns, width=10).pack(pady=2)
        ttk.Button(button_frame, text="← Remove", command=self.remove_selected_columns, width=10).pack(pady=2)
        ttk.Button(button_frame, text="Add All", command=self.add_all_columns, width=10).pack(pady=2)
        ttk.Button(button_frame, text="Remove All", command=self.remove_all_columns, width=10).pack(pady=2)
        
        # Right side - Selected columns
        right_frame = ttk.Frame(listbox_frame)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        ttk.Label(right_frame, text="Selected Columns for Duplicate Check:").pack(anchor=tk.W)
        
        self.selected_listbox = tk.Listbox(right_frame, height=6)
        self.selected_listbox.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        
        # Action buttons below
        action_frame = ttk.Frame(col_frame)
        action_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(action_frame, text="Find Duplicates in Selected Columns", 
                command=self.find_duplicates_multi, width=30).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(action_frame, text="Clear Selection", 
                command=self.clear_column_selection, width=15).pack(side=tk.LEFT)
        
        self.suggest_label = ttk.Label(col_frame, text="Load a file to see suggestions", wraplength=800)
        self.suggest_label.pack(fill=tk.X, pady=(10, 0))
        
        # Progress
        progress_frame = ttk.LabelFrame(content, text="Progress", padding="10")
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        self.progress_manager = ProgressManager(progress_frame)
        
        # Buttons
        btn_frame = ttk.Frame(content)
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(btn_frame, text="Remove Duplicates", command=self.remove_duplicates, width=18).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="Import to SRIS", command=self.send_to_php, width=18).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="Clear", command=self.clear_data, width=12).pack(side=tk.LEFT)
        
        # Preview section
        preview_frame = ttk.LabelFrame(content, text="Data Preview", padding="10")
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Set a minimum height for the preview
        preview_frame.pack_propagate(False)
        preview_frame.config(height=250)
        
        tree_container = ttk.Frame(preview_frame)
        tree_container.pack(fill=tk.BOTH, expand=True)
        
        h_scrollbar = ttk.Scrollbar(tree_container, orient=tk.HORIZONTAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        v_scrollbar = ttk.Scrollbar(tree_container)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree = ttk.Treeview(
            tree_container, 
            show="headings",
            xscrollcommand=h_scrollbar.set,
            yscrollcommand=v_scrollbar.set,
            height=10,
            selectmode="extended"
        )
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        h_scrollbar.config(command=self.tree.xview)
        v_scrollbar.config(command=self.tree.yview)
        
        self.tree.bind('<ButtonRelease-1>', self.on_column_resize)
        
        nav_frame = ttk.Frame(preview_frame)
        nav_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(nav_frame, text="Jump to column:").pack(side=tk.LEFT, padx=(0, 5))
        self.column_nav = ttk.Combobox(nav_frame, state="readonly", width=30)
        self.column_nav.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ttk.Button(nav_frame, text="Go", command=self.jump_to_column).pack(side=tk.LEFT)
        
        resize_frame = ttk.Frame(preview_frame)
        resize_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(resize_frame, text="Column Width:").pack(side=tk.LEFT, padx=(0, 5))
        self.width_var = tk.IntVar(value=100)
        ttk.Spinbox(resize_frame, from_=50, to=500, textvariable=self.width_var, width=10).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(resize_frame, text="Apply to Selected", command=self.resize_selected_column).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(resize_frame, text="Apply to All", command=self.resize_all_columns).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(resize_frame, text="Reset to Default", command=self.reset_column_widths).pack(side=tk.LEFT)
        
        # Results section
        results_frame = ttk.LabelFrame(content, text="Results", padding="10")
        results_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.results_text = scrolledtext.ScrolledText(results_frame, height=6)
        self.results_text.pack(fill=tk.BOTH, expand=True)
        
        self.log("Welcome to Data Processor")
        self.log("1. Browse and load a file")
        self.log("2. Select target repository (EGACE or Assessment Certificates)")
        self.log("3. Select columns for duplicate checking")
        self.log("4. Click 'Find Duplicates in Selected Columns'")

    def on_table_selected(self):
        """Handle table selection change with validation"""
        selected = self.table_var.get()
        
        if selected == "EGACE":
            self.target_table.set("egace")
            self.table_desc_label.config(text="EGACE (Evaluation, Graduation, and Certification of Education) records - Saves to 'records' table")
        else:
            self.target_table.set("assessment_certificates")
            self.table_desc_label.config(text="Assessment Certificates records - Saves to 'assessment_certificates' table")
        
        if self.data_processor.dataframe is not None:
            is_valid, message, missing_columns = self.validate_file_for_table(
                self.data_processor.dataframe,
                self.target_table.get()
            )
            
            if is_valid:
                self.log(f"✓ File validated for {selected} table")
            else:
                self.log(f"⚠ File may not be compatible with {selected} table. Missing {len(missing_columns)} columns.")
        
        self.log(f"✓ Target table changed to: {selected}")
    
    def setup_settings_tab(self, parent):
        """Setup the settings tab"""
        php_frame = ttk.LabelFrame(parent, text="API Endpoint Configuration", padding="15")
        php_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(php_frame, text="Current Endpoint:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        
        endpoint_row = ttk.Frame(php_frame)
        endpoint_row.pack(fill=tk.X, pady=(0, 10))
        
        self.settings_endpoint = ttk.Entry(endpoint_row, textvariable=self.php_endpoint, width=80)
        self.settings_endpoint.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(endpoint_row, text="Save", command=self.save_php_endpoint).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(endpoint_row, text="Test", command=self.test_php_endpoint).pack(side=tk.LEFT)
        
        help_text = "Enter the URL of your API endpoint that will receive the data.\n"
        help_text += "Example: http://localhost/process_data.php or https://your-server.com/endpoint.php"
        ttk.Label(php_frame, text=help_text, foreground='gray', justify=tk.LEFT).pack(anchor=tk.W)
        
        display_frame = ttk.LabelFrame(parent, text="Display Settings", padding="15")
        display_frame.pack(fill=tk.X, padx=10, pady=10)
        
        rows_frame = ttk.Frame(display_frame)
        rows_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(rows_frame, text="Preview Rows:").pack(side=tk.LEFT, padx=(0, 10))
        self.preview_rows_var = tk.IntVar(value=100)
        ttk.Spinbox(rows_frame, from_=10, to=500, textvariable=self.preview_rows_var, width=10).pack(side=tk.LEFT)
        
        ttk.Button(display_frame, text="Apply Display Settings", 
                  command=self.apply_display_settings).pack(anchor=tk.W)
        
        about_frame = ttk.LabelFrame(parent, text="About", padding="15")
        about_frame.pack(fill=tk.X, padx=10, pady=10)
        
        about_text = "Data Processor\n"
        about_text += "A tool for processing CSV and Excel files, detecting duplicates, and importing data to API endpoints.\n\n"
        about_text += "Features:\n"
        about_text += "• Load CSV and Excel files\n"
        about_text += "• Auto-detect column headers\n"
        about_text += "• Find duplicate values in single or multiple columns\n"
        about_text += "• Remove duplicates with multiple strategies\n"
        about_text += "• Import data to an API endpoints\n"
        about_text += "• Select target table (EGACE or Assessment Certificates)\n"
        about_text += "• Table validation to prevent mismatches\n"
        about_text += "• Resizable columns with persistent widths\n"
        about_text += "• Settings saved in SQLite database\n"
        about_text += "\nLogged in as: " + (self.user_data.get('email', 'Unknown'))
        
        ttk.Label(about_frame, text=about_text, justify=tk.LEFT).pack(anchor=tk.W)
    
    def setup_recent_tab(self, parent):
        """Setup the recent files tab"""
        recent_frame = ttk.LabelFrame(parent, text="Recent Files", padding="15")
        recent_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        columns = ('filename', 'path', 'last_opened', 'open_count')
        self.recent_tree = ttk.Treeview(recent_frame, columns=columns, show='headings', height=15)
        
        self.recent_tree.heading('filename', text='Filename')
        self.recent_tree.heading('path', text='Path')
        self.recent_tree.heading('last_opened', text='Last Opened')
        self.recent_tree.heading('open_count', text='Times Opened')
        
        self.recent_tree.column('filename', width=200)
        self.recent_tree.column('path', width=400)
        self.recent_tree.column('last_opened', width=150)
        self.recent_tree.column('open_count', width=100)
        
        v_scrollbar = ttk.Scrollbar(recent_frame, orient=tk.VERTICAL, command=self.recent_tree.yview)
        h_scrollbar = ttk.Scrollbar(recent_frame, orient=tk.HORIZONTAL, command=self.recent_tree.xview)
        self.recent_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        self.recent_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.recent_tree.bind('<Double-1>', self.on_recent_file_double_click)
        
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(btn_frame, text="Refresh", command=self.refresh_recent_files).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="Clear History", command=self.clear_recent_files).pack(side=tk.LEFT)
        
        self.refresh_recent_files()
    
    def apply_display_settings(self):
        """Apply display settings"""
        self.preview_rows_limit = self.preview_rows_var.get()
        if self.data_processor.dataframe is not None:
            self.show_preview()
        self.log(f"✓ Display settings applied: Rows={self.preview_rows_limit}")
        messagebox.showinfo("Success", "Display settings applied successfully!")
    
    def refresh_recent_files(self):
        """Refresh the recent files list"""
        for item in self.recent_tree.get_children():
            self.recent_tree.delete(item)
        
        recent_files = self.settings_db.get_recent_files(20)
        
        for file_info in recent_files:
            filename = os.path.basename(file_info['path'])
            self.recent_tree.insert('', 'end', values=(
                filename,
                file_info['path'],
                file_info['last_opened'][:19] if file_info['last_opened'] else 'Unknown',
                file_info['open_count']
            ))
    
    def on_recent_file_double_click(self, event):
        """Handle double-click on recent file"""
        selection = self.recent_tree.selection()
        if selection:
            item = self.recent_tree.item(selection[0])
            file_path = item['values'][1]
            if os.path.exists(file_path):
                self.file_path.set(file_path)
                self.load_file()
            else:
                messagebox.showerror("Error", f"File not found: {file_path}")
    
    def clear_recent_files(self):
        """Clear recent files history"""
        if messagebox.askyesno("Confirm", "Clear recent files history?"):
            if self.settings_db.clear_recent_files():
                self.refresh_recent_files()
                self.log("✓ Recent files history cleared")
    
    def save_php_endpoint(self):
        """Save the PHP endpoint to database"""
        url = self.php_endpoint.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a URL")
            return
        
        if self.settings_db.save_php_endpoint(url):
            self.log(f"✓ API endpoint saved: {url}")
            messagebox.showinfo("Success", "API endpoint saved successfully!")
        else:
            messagebox.showerror("Error", "Failed to save endpoint")
    
    def on_column_resize(self, event):
        """Handle column resize event to save widths"""
        try:
            if not self.tree["columns"]:
                return
            
            region = self.tree.identify_region(event.x, event.y)
            if region == "separator":
                for col in self.tree["columns"]:
                    try:
                        width = self.tree.column(col, 'width')
                        self.column_widths[col] = width
                    except:
                        pass
                self.save_column_widths()
        except:
            pass
    
    def browse_file(self):
        """Browse for file"""
        file_types = [
            ("All files", "*.csv *.xlsx *.xls"),
            ("CSV", "*.csv"),
            ("Excel", "*.xlsx *.xls")
        ]
        filename = filedialog.askopenfilename(filetypes=file_types)
        if filename:
            self.file_path.set(filename)
    
    def load_file(self):
        """Load file"""
        if not self.file_path.get():
            messagebox.showerror("Error", "Select a file first")
            return
        
        self.settings_db.add_recent_file(self.file_path.get())
        self.progress_manager.start(100, "Loading...")
        thread = threading.Thread(target=self._load_thread)
        thread.daemon = True
        thread.start()
    
    def _load_thread(self):
        """Load thread"""
        try:
            df, info = self.data_processor.read_file(self.file_path.get())
            self.data_processor.dataframe = df
            self.file_info = info
            self.root.after(0, self._load_complete)
        except Exception as e:
            error_msg = str(e)
            self.root.after(0, lambda: self._load_failed(error_msg))
    
    def _load_complete(self):
        """Load complete"""
        self.progress_manager.complete("Loaded")
        
        saved_widths = self.load_column_widths(self.file_path.get())
        self.column_widths = saved_widths
        self.column_display_names = {}
        self.column_reverse_lookup = {}
        self.selected_columns = []
        
        self.raw_columns = list(self.data_processor.dataframe.columns)
        
        full_path = self.file_path.get()
        filename = os.path.basename(full_path)
        
        self.file_info['filename'] = filename
        self.file_info['full_path'] = full_path
        self.file_info['row_count'] = len(self.data_processor.dataframe)
        self.file_info['column_count'] = len(self.raw_columns)
        
        self.data_processor.file_info['filename'] = filename
        self.data_processor.file_info['full_path'] = full_path
        
        display_columns = []
        name_count = {}
        
        for i, col in enumerate(self.raw_columns):
            base_name = self.get_safe_column_name(col, i)
            if base_name in name_count:
                name_count[base_name] += 1
                display_name = f"{base_name}_{name_count[base_name]}"
            else:
                name_count[base_name] = 1
                display_name = base_name
            
            display_columns.append(display_name)
            self.column_display_names[col] = display_name
            self.column_reverse_lookup[display_name] = col
        
        info = f"File: {filename}\n"
        info += f"Rows: {len(self.data_processor.dataframe)}\n"
        info += f"Columns: {len(self.raw_columns)}"
        self.info_label.config(text=info)
        
        self.column_listbox.delete(0, tk.END)
        for display_name in display_columns:
            self.column_listbox.insert(tk.END, display_name)
        
        suggestions = self.data_processor.suggest_duplicate_columns(self.data_processor.dataframe)
        if suggestions:
            display_suggestions = []
            for col in suggestions:
                if col in self.column_display_names:
                    display_suggestions.append(self.column_display_names[col])
                else:
                    display_suggestions.append(str(col))
            self.suggest_label.config(text=f"Suggested columns for duplicate detection: {', '.join(display_suggestions)}")
        
        self.show_preview()
        self.refresh_recent_files()
        
        self.log(f"✓ Loaded {len(self.data_processor.dataframe)} rows")
        self.log(f"✓ Columns: {len(display_columns)}")
        self.log(f"✓ Filename: {filename}")
    
    def _load_failed(self, error_msg):
        """Load failed"""
        self.progress_manager.stop()
        messagebox.showerror("Error", f"Load failed: {error_msg}")
        self.log(f"✗ Load failed: {error_msg}")
    
    def get_safe_column_name(self, col, index=None):
        """Get a safe display name for a column"""
        try:
            if col is None:
                return f"Column_{index+1}" if index is not None else "Column"
            if pd.isna(col):
                return f"Column_{index+1}" if index is not None else "Column"
            
            name = str(col).strip()
            if name == "":
                return f"Column_{index+1}" if index is not None else "Column"
            name = name.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
            name = name.replace('|', '_').replace(':', '_').replace(';', '_')
            if len(name) > 50:
                name = name[:47] + "..."
            return name
        except:
            return f"Column_{index+1}" if index is not None else "Column"
    
    def safe_value_str(self, value):
        """Safely convert any value to string"""
        try:
            if value is None:
                return "NULL"
            if hasattr(value, 'item'):
                try:
                    value = value.item()
                except:
                    pass
            if pd.isna(value):
                return "NULL"
            result = str(value)
            result = result.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
            return result
        except:
            return "ERROR"
    
    def show_preview(self):
        """Show data preview with all columns"""
        try:
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.tree["columns"] = []
            
            if self.data_processor.dataframe is None:
                return
            
            display_columns = []
            for raw_col in self.raw_columns:
                if raw_col in self.column_display_names:
                    display_columns.append(self.column_display_names[raw_col])
                else:
                    safe_name = self.get_safe_column_name(raw_col, len(display_columns))
                    display_columns.append(safe_name)
                    self.column_display_names[raw_col] = safe_name
                    self.column_reverse_lookup[safe_name] = raw_col
            
            self.tree["columns"] = display_columns
            
            for i, (raw_col, display_col) in enumerate(zip(self.raw_columns, display_columns)):
                self.tree.heading(display_col, text=display_col)
                
                width = None
                if display_col in self.column_widths:
                    width = self.column_widths[display_col]
                elif raw_col in self.column_widths:
                    width = self.column_widths[raw_col]
                
                if width:
                    self.tree.column(display_col, width=width, minwidth=50, stretch=True)
                else:
                    default_width = min(200, max(80, len(display_col) * 10))
                    self.tree.column(display_col, width=default_width, minwidth=50, stretch=True)
            
            preview = self.data_processor.dataframe.head(self.preview_rows_limit)
            
            for _, row in preview.iterrows():
                values = []
                for raw_col in self.raw_columns:
                    try:
                        val = row[raw_col]
                        str_val = self.safe_value_str(val)
                        if len(str_val) > 100:
                            str_val = str_val[:97] + "..."
                        values.append(str_val)
                    except:
                        values.append("ERROR")
                self.tree.insert("", "end", values=values)
            
            if display_columns:
                self.column_nav.set(display_columns[0])
                
        except Exception as e:
            print(f"Error in show_preview: {e}")
            traceback.print_exc()
            self.log(f"✗ Error displaying preview: {str(e)}")
    
    def resize_selected_column(self):
        """Resize the selected column to the specified width"""
        try:
            display_col = self.column_nav.get()
            if not display_col or display_col not in self.tree["columns"]:
                messagebox.showerror("Error", "Please select a column from the dropdown")
                return
            
            raw_col = self.column_reverse_lookup.get(display_col)
            new_width = self.width_var.get()
            self.tree.column(display_col, width=new_width)
            
            if raw_col:
                self.column_widths[raw_col] = new_width
            self.column_widths[display_col] = new_width
            self.save_column_widths()
            
            self.log(f"✓ Resized column '{display_col}' to {new_width} pixels")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to resize column: {str(e)}")
    
    def resize_all_columns(self):
        """Resize all columns to the specified width"""
        try:
            new_width = self.width_var.get()
            for display_col in self.tree["columns"]:
                self.tree.column(display_col, width=new_width)
                raw_col = self.column_reverse_lookup.get(display_col)
                if raw_col:
                    self.column_widths[raw_col] = new_width
                self.column_widths[display_col] = new_width
            self.save_column_widths()
            self.log(f"✓ Resized all columns to {new_width} pixels")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to resize columns: {str(e)}")
    
    def reset_column_widths(self):
        """Reset all columns to default widths"""
        try:
            self.column_widths = {}
            for display_col in self.tree["columns"]:
                default_width = min(200, max(80, len(display_col) * 10))
                self.tree.column(display_col, width=default_width)
            self.save_column_widths()
            self.log("✓ Reset all columns to default widths")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to reset columns: {str(e)}")
    
    def jump_to_column(self):
        """Jump to a specific column"""
        try:
            column = self.column_nav.get()
            if column and column in self.tree["columns"]:
                columns = list(self.tree["columns"])
                col_index = columns.index(column)
                x_pos = 0
                for i in range(col_index):
                    x_pos += self.tree.column(columns[i], 'width')
                total_width = sum(self.tree.column(c, 'width') for c in columns)
                if total_width > 0:
                    self.tree.xview_moveto(x_pos / total_width)
        except Exception as e:
            print(f"Error jumping to column: {e}")
    
    # ========== Multi-Column Selection Methods ==========
    
    def add_selected_columns(self):
        """Add selected columns from listbox to selected list"""
        selected_indices = self.column_listbox.curselection()
        for idx in selected_indices:
            display_name = self.column_listbox.get(idx)
            if display_name not in self.selected_columns:
                self.selected_columns.append(display_name)
        self.update_selected_listbox()
    
    def remove_selected_columns(self):
        """Remove selected columns from selected list"""
        selected_indices = self.selected_listbox.curselection()
        for idx in sorted(selected_indices, reverse=True):
            if idx < len(self.selected_columns):
                del self.selected_columns[idx]
        self.update_selected_listbox()
    
    def add_all_columns(self):
        """Add all columns to selected list"""
        all_columns = list(self.column_listbox.get(0, tk.END))
        self.selected_columns = all_columns
        self.update_selected_listbox()
    
    def remove_all_columns(self):
        """Remove all columns from selected list"""
        self.selected_columns = []
        self.update_selected_listbox()
    
    def clear_column_selection(self):
        """Clear all column selections"""
        self.selected_columns = []
        self.update_selected_listbox()
        self.column_listbox.selection_clear(0, tk.END)
    
    def update_selected_listbox(self):
        """Update the selected columns listbox"""
        self.selected_listbox.delete(0, tk.END)
        for col in self.selected_columns:
            self.selected_listbox.insert(tk.END, col)
    
    def get_raw_column_names(self, display_names):
        """Convert display names back to raw column names"""
        raw_names = []
        for display in display_names:
            for raw, disp in self.column_display_names.items():
                if disp == display:
                    raw_names.append(raw)
                    break
            else:
                raw_names.append(display)
        return raw_names
    
    def find_duplicates_multi(self):
        """Find duplicates based on selected columns with table validation"""
        if self.data_processor.dataframe is None:
            messagebox.showerror("Error", "Load a file first")
            return
        
        if not self.selected_columns:
            messagebox.showerror("Error", "Please select at least one column")
            return
        
        target_table = self.target_table.get()
        is_valid, message, missing_columns = self.validate_file_for_table(
            self.data_processor.dataframe, 
            target_table
        )
        
        if not is_valid:
            self.show_mismatch_warning(
                "EGACE" if target_table == 'egace' else "Assessment Certificates",
                missing_columns,
                self._proceed_with_duplicate_detection
            )
            return
        
        self._proceed_with_duplicate_detection()
    
    def _proceed_with_duplicate_detection(self):
        """Proceed with duplicate detection after validation"""
        raw_columns = self.get_raw_column_names(self.selected_columns)
        self.progress_manager.start(100, f"Analyzing {len(raw_columns)} column(s) for duplicates...")
        thread = threading.Thread(target=self._find_multi_thread, args=(raw_columns,))
        thread.daemon = True
        thread.start()
    
    def _find_multi_thread(self, columns):
        """Thread for finding duplicates in multiple columns"""
        try:
            self.data_processor.duplicate_columns = columns
            self.data_processor.process_data_multi(self.data_processor.dataframe, columns)
            
            if hasattr(self.data_processor, 'duplicate_combinations'):
                dup_count = len(self.data_processor.duplicate_combinations)
                total_records = len(self.data_processor.dataframe)
                duplicate_records = 0
                if self.data_processor.duplicate_combinations:
                    duplicate_records = sum(len(records) for records in self.data_processor.duplicate_combinations.values())
                
                if dup_count > 0:
                    status_msg = f"✓ Found {dup_count} duplicate combinations affecting {duplicate_records} records"
                else:
                    status_msg = "✓ No duplicates found"
                
                self.root.after(0, lambda: self._find_complete_with_stats(dup_count, duplicate_records, total_records, status_msg, True))
            else:
                self.root.after(0, self._find_complete)
                
        except Exception as e:
            error_msg = str(e)
            self.root.after(0, lambda: self._find_failed(error_msg))
    
    def _find_complete_with_stats(self, dup_count, duplicate_records, total_records, status_msg, is_multi=False):
        """Handle successful duplicate finding with statistics"""
        self.progress_manager.complete(status_msg)
        summary = self.data_processor.get_duplicate_summary()
        
        if is_multi:
            column_names = summary.get('column_names', [])
            display_names = [self.column_display_names.get(col, col) for col in column_names]
            
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(tk.END, "=== MULTI-COLUMN DUPLICATE ANALYSIS ===\n\n")
            self.results_text.insert(tk.END, f"Columns analyzed: {', '.join(display_names)}\n")
            self.results_text.insert(tk.END, f"Duplicate combinations found: {dup_count}\n")
            self.results_text.insert(tk.END, f"Total duplicate records: {duplicate_records}\n")
            self.results_text.insert(tk.END, f"Unique records: {total_records - duplicate_records}\n\n")
            
            if dup_count > 0 and 'duplicate_examples' in summary:
                self.results_text.insert(tk.END, "Sample duplicate combinations:\n")
                for combo, records in list(summary['duplicate_examples'].items())[:5]:
                    self.results_text.insert(tk.END, f"\nCombination: {combo}\n")
                    for rec in records[:3]:
                        self.results_text.insert(tk.END, f"  Row {rec['row_index']}\n")
        else:
            column_name = summary.get('column_name', 'Unknown')
            display_name = self.column_display_names.get(column_name, column_name)
            
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(tk.END, "=== DUPLICATE ANALYSIS ===\n\n")
            self.results_text.insert(tk.END, f"Column: {display_name}\n")
            self.results_text.insert(tk.END, f"Duplicate values found: {dup_count}\n")
            self.results_text.insert(tk.END, f"Duplicate records: {duplicate_records}\n")
            self.results_text.insert(tk.END, f"Unique records: {total_records - duplicate_records}\n")
        
        self.log(f"✓ Found {dup_count} duplicate {'combinations' if is_multi else 'values'}")
    
    def _find_complete(self):
        """Find complete for backward compatibility"""
        summary = self.data_processor.get_duplicate_summary()
        total_records = len(self.data_processor.dataframe)
        
        if hasattr(self.data_processor, 'duplicate_combinations') and self.data_processor.duplicate_combinations:
            dup_count = len(self.data_processor.duplicate_combinations)
            duplicate_records = sum(len(records) for records in self.data_processor.duplicate_combinations.values())
            is_multi = True
        else:
            dup_count = summary['total_duplicate_values']
            duplicate_records = summary['total_duplicate_occurrences']
            is_multi = False
        
        if dup_count > 0:
            if is_multi:
                status_msg = f"✓ Found {dup_count} duplicate combinations affecting {duplicate_records} records"
            else:
                status_msg = f"✓ Found {dup_count} duplicate values affecting {duplicate_records} records"
        else:
            status_msg = "✓ No duplicates found"
        
        self.progress_manager.complete(status_msg)
        
        if is_multi:
            column_names = summary.get('column_names', self.data_processor.duplicate_columns)
            display_names = [self.column_display_names.get(col, col) for col in column_names]
            
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(tk.END, "=== MULTI-COLUMN DUPLICATE ANALYSIS ===\n\n")
            self.results_text.insert(tk.END, f"Columns analyzed: {', '.join(display_names)}\n")
            self.results_text.insert(tk.END, f"Duplicate combinations found: {dup_count}\n")
            self.results_text.insert(tk.END, f"Total duplicate records: {duplicate_records}\n")
            self.results_text.insert(tk.END, f"Unique records: {total_records - duplicate_records}\n\n")
            
            if dup_count > 0 and 'duplicate_examples' in summary:
                self.results_text.insert(tk.END, "Sample duplicate combinations:\n")
                for combo, records in list(summary['duplicate_examples'].items())[:5]:
                    self.results_text.insert(tk.END, f"\nCombination: {combo}\n")
                    for rec in records[:3]:
                        self.results_text.insert(tk.END, f"  Row {rec['row_index']}\n")
        else:
            column_name = summary.get('column_name', 'Unknown')
            display_name = self.column_display_names.get(column_name, column_name)
            
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(tk.END, "=== DUPLICATE ANALYSIS ===\n\n")
            self.results_text.insert(tk.END, f"Column: {display_name}\n")
            self.results_text.insert(tk.END, f"Duplicate values found: {dup_count}\n")
            self.results_text.insert(tk.END, f"Duplicate records: {duplicate_records}\n")
            self.results_text.insert(tk.END, f"Unique records: {total_records - duplicate_records}\n")
        
        self.log(f"✓ Found {dup_count} duplicate {'combinations' if is_multi else 'values'}")
    
    def _find_failed(self, error_msg):
        """Handle duplicate finding failure"""
        self.progress_manager.stop()
        self.progress_manager.update_status("Analysis failed")
        messagebox.showerror("Error", f"Analysis failed: {error_msg}")
        self.log(f"✗ Analysis failed: {error_msg}")
    
    def find_duplicates(self):
        """Find duplicates - single column mode"""
        if self.data_processor.dataframe is None:
            messagebox.showerror("Error", "Load a file first")
            return
        
        if not self.selected_columns:
            if self.raw_columns:
                first_col = self.raw_columns[0]
                display_name = self.column_display_names.get(first_col, first_col)
                self.selected_columns = [display_name]
                self.update_selected_listbox()
            else:
                messagebox.showerror("Error", "No columns available")
                return
        
        self.find_duplicates_multi()
    
    def test_php_endpoint(self):
        """Test the PHP endpoint"""
        url = self.php_endpoint.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter an API endpoint URL")
            return
        
        self.progress_manager.start(100, "Testing endpoint...")
        
        def test():
            try:
                import requests
                start_time = time.time()
                response = requests.get(url, timeout=5)
                elapsed = time.time() - start_time
                
                if response.status_code == 200:
                    self.root.after(0, lambda: self._test_completed(True, f"✓ Endpoint reachable ({(elapsed*1000):.0f}ms)"))
                else:
                    self.root.after(0, lambda: self._test_completed(False, f"✗ HTTP {response.status_code}"))
            except Exception as ex:
                error_msg = str(ex)
                self.root.after(0, lambda: self._test_completed(False, f"✗ Connection failed: {error_msg}"))
        
        thread = threading.Thread(target=test)
        thread.daemon = True
        thread.start()
    
    def _test_completed(self, success, message):
        """Handle test completion"""
        self.progress_manager.complete("Test completed")
        if success:
            messagebox.showinfo("Success", message)
            self.log(message)
        else:
            messagebox.showerror("Error", message)
            self.log(message)
    
    def remove_duplicates(self):
        """Remove duplicates dialog"""
        if not self.data_processor.duplicates and not hasattr(self.data_processor, 'duplicate_combinations'):
            messagebox.showinfo("Info", "No duplicates found")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Remove Duplicates")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        
        frame = ttk.Frame(dialog, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        summary = self.data_processor.get_duplicate_summary()
        
        if hasattr(self.data_processor, 'duplicate_combinations') and self.data_processor.duplicate_combinations:
            dup_text = f"Found {summary['total_duplicate_values']} duplicate combinations"
        else:
            dup_text = f"Found {summary['total_duplicate_values']} duplicate values"
        
        ttk.Label(frame, text=dup_text).pack(pady=10)
        ttk.Label(frame, text=f"Affecting {summary['total_duplicate_occurrences']} records").pack()
        
        ttk.Label(frame, text="Strategy:").pack(pady=(20,5))
        strategy_var = tk.StringVar(value="keep_first")
        ttk.Radiobutton(frame, text="Keep First", variable=strategy_var, value="keep_first").pack()
        ttk.Radiobutton(frame, text="Keep Last", variable=strategy_var, value="keep_last").pack()
        ttk.Radiobutton(frame, text="Remove All", variable=strategy_var, value="remove_all").pack()
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=20)
        
        def on_remove():
            strategy = strategy_var.get()
            dialog.destroy()
            self._remove_and_export(strategy)
        
        ttk.Button(btn_frame, text="Remove", command=on_remove).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT)
    
    def _remove_and_export(self, strategy):
        """Remove and export"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv"), ("Excel", "*.xlsx")]
        )
        if not filename:
            return
        
        format = "csv" if filename.endswith('.csv') else "excel"
        
        if hasattr(self.data_processor, 'duplicate_combinations') and self.data_processor.duplicate_combinations:
            dup_count = len(self.data_processor.duplicate_combinations)
            self.progress_manager.start(100, f"Removing {dup_count} duplicate combinations...")
        elif self.data_processor.duplicates:
            dup_count = len(self.data_processor.duplicates)
            self.progress_manager.start(100, f"Removing {dup_count} duplicate values...")
        else:
            self.progress_manager.start(100, "Removing duplicates...")
        
        def process():
            try:
                if hasattr(self.data_processor, 'duplicate_columns') and self.data_processor.duplicate_columns:
                    cleaned, removed = self.data_processor.remove_duplicates_multi(strategy)
                else:
                    cleaned, removed = self.data_processor.remove_duplicates(strategy)
                self.data_processor.export_data(cleaned, filename, format)
                self.root.after(0, lambda: self._remove_complete(removed, filename))
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda: self._remove_failed(error_msg))
        
        thread = threading.Thread(target=process)
        thread.daemon = True
        thread.start()
    
    def _remove_complete(self, removed, filename):
        """Remove complete"""
        self.progress_manager.complete(f"✓ Removed {removed} duplicate records")
        messagebox.showinfo("Success", f"Removed {removed} duplicates\nSaved to: {filename}")
        self.log(f"✓ Removed {removed} duplicates, saved to {filename}")
    
    def _remove_failed(self, error_msg):
        """Remove failed"""
        self.progress_manager.stop()
        messagebox.showerror("Error", f"Failed: {error_msg}")
        self.log(f"✗ Failed: {error_msg}")
    
    def send_to_php(self):
        """Send to PHP with simplified statistics"""
        # Check if we have any processed data
        has_processed = (hasattr(self.data_processor, 'processed_data') and self.data_processor.processed_data) or \
                       (hasattr(self.data_processor, 'processed_data_multi') and self.data_processor.processed_data_multi)
        
        if not has_processed:
            if self.data_processor.dataframe is not None:
                if messagebox.askyesno("No Analysis", 
                                       "No duplicate analysis found. Send raw data without duplicate checking?"):
                    self._send_raw_data_to_php()
                return
            else:
                messagebox.showerror("Error", "No data loaded")
                return
        
        # Get the columns that were analyzed for duplicates
        if hasattr(self.data_processor, 'duplicate_columns') and self.data_processor.duplicate_columns:
            analyzed_columns = self.data_processor.duplicate_columns
        elif self.data_processor.duplicate_column:
            analyzed_columns = [self.data_processor.duplicate_column]
        else:
            analyzed_columns = []
        
        # Get display names for columns
        display_columns = [self.column_display_names.get(col, col) for col in analyzed_columns]
        
        # Calculate simplified statistics
        total_records = len(self.data_processor.dataframe)
        
        if hasattr(self.data_processor, 'duplicate_combinations') and self.data_processor.duplicate_combinations:
            duplicate_count = len(self.data_processor.duplicate_combinations)
        elif self.data_processor.duplicates:
            duplicate_count = len(self.data_processor.duplicates)
        else:
            duplicate_count = 0
        
        unique_records = total_records - duplicate_count
        
        # Create the dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Import Data to an API Endpoint - Options")
        dialog.geometry("600x520")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Main container with grid layout
        main_container = ttk.Frame(dialog, padding="15")
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid weights
        main_container.grid_rowconfigure(0, weight=0)
        main_container.grid_rowconfigure(1, weight=1)
        main_container.grid_rowconfigure(2, weight=0)
        main_container.grid_columnconfigure(0, weight=1)
        
        # Title
        title_frame = ttk.Frame(main_container)
        title_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(title_frame, text="Import Data", 
                 font=('Arial', 14, 'bold')).pack(anchor=tk.W)
        
        # Scrollable content area
        content_frame = ttk.Frame(main_container)
        content_frame.grid(row=1, column=0, sticky="nsew")
        content_frame.grid_rowconfigure(0, weight=1)
        content_frame.grid_columnconfigure(0, weight=1)
        
        # Canvas with scrollbar for content
        canvas = tk.Canvas(content_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # ===== CONTENT IN SCROLLABLE FRAME =====
        
        # Target Table Info
        table_frame = ttk.LabelFrame(scrollable_frame, text="Target Repository", padding="10")
        table_frame.pack(fill=tk.X, pady=(0, 8))
        
        current_table = self.table_var.get()
        ttk.Label(table_frame, text=f"Selected Table: {current_table}", 
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        
        # Current endpoint info
        endpoint_frame = ttk.LabelFrame(scrollable_frame, text="API Endpoint", padding="10")
        endpoint_frame.pack(fill=tk.X, pady=(0, 8))
        
        endpoint_text = self.php_endpoint.get()
        endpoint_label = ttk.Label(endpoint_frame, text=endpoint_text, wraplength=520)
        endpoint_label.pack(anchor=tk.W)
        
        # Column info
        column_frame = ttk.LabelFrame(scrollable_frame, text="Duplicate Analysis Columns", padding="10")
        column_frame.pack(fill=tk.X, pady=(0, 8))
        
        if display_columns:
            columns_text = ', '.join(display_columns)
        else:
            columns_text = "No columns analyzed"
        
        ttk.Label(column_frame, text=columns_text, 
                 font=('Arial', 10, 'bold'), wraplength=520).pack(anchor=tk.W)
        
        # Data stats
        stats_frame = ttk.LabelFrame(scrollable_frame, text="Data Statistics", padding="10")
        stats_frame.pack(fill=tk.X, pady=(0, 8))
        
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill=tk.X)
        
        # Total Records
        ttk.Label(stats_grid, text="Total Records:", width=18, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Label(stats_grid, text=str(total_records), font=('Arial', 10, 'bold')).grid(row=0, column=1, sticky=tk.W, pady=2)
        
        # Duplicates Detected
        if duplicate_count > 0:
            ttk.Label(stats_grid, text="Duplicates Detected:", width=18, anchor=tk.W).grid(row=1, column=0, sticky=tk.W, pady=2)
            ttk.Label(stats_grid, text=str(duplicate_count), 
                     font=('Arial', 10, 'bold'), foreground='orange').grid(row=1, column=1, sticky=tk.W, pady=2)
            
            ttk.Label(stats_grid, text="Unique Records:", width=18, anchor=tk.W).grid(row=2, column=0, sticky=tk.W, pady=2)
            ttk.Label(stats_grid, text=str(unique_records), 
                     font=('Arial', 10, 'bold'), foreground='green').grid(row=2, column=1, sticky=tk.W, pady=2)
        
        # Options
        options_frame = ttk.LabelFrame(scrollable_frame, text="Send Options", padding="10")
        options_frame.pack(fill=tk.X, pady=(0, 8))
        
        self.send_option = tk.StringVar(value="all")
        
        ttk.Radiobutton(options_frame, text=f"Send ALL data ({total_records} records)", 
                       variable=self.send_option, value="all").pack(anchor=tk.W, pady=2)
        
        if duplicate_count > 0:
            ttk.Radiobutton(options_frame, text=f"Remove duplicates (keep first occurrence - {unique_records} records)", 
                           variable=self.send_option, value="keep_first").pack(anchor=tk.W, pady=2)
            ttk.Radiobutton(options_frame, text=f"Send only unique records ({unique_records} records)", 
                           variable=self.send_option, value="remove_all").pack(anchor=tk.W, pady=2)
        else:
            ttk.Label(options_frame, text="✓ No duplicates found. All records are unique.", 
                     foreground='green').pack(anchor=tk.W, pady=5)
        
        if duplicate_count > 0:
            warning_frame = ttk.Frame(options_frame)
            warning_frame.pack(fill=tk.X, pady=(5, 0))
            ttk.Label(warning_frame, text="⚠️ Sending duplicates may cause duplicate entries in database", 
                     foreground='orange').pack()
        
        # Buttons at the bottom
        btn_frame = ttk.Frame(main_container)
        btn_frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        
        ttk.Button(btn_frame, text="Send", 
                  command=lambda: self._process_send_option(dialog), width=12).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="Cancel", 
                  command=dialog.destroy, width=12).pack(side=tk.LEFT)
        
        # Bind canvas resize to update window width
        def _on_canvas_configure(event):
            canvas.itemconfig(1, width=event.width)
        
        canvas.bind('<Configure>', _on_canvas_configure)
        
        # Enable mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Clean up mousewheel binding when dialog is destroyed
        def _on_dialog_destroy(event):
            canvas.unbind_all("<MouseWheel>")
        
        dialog.bind("<Destroy>", _on_dialog_destroy)
    
    def _process_send_option(self, dialog):
        """Process the selected send option"""
        option = self.send_option.get()
        dialog.destroy()
        
        if option == "all":
            if hasattr(self.data_processor, 'processed_data_multi') and self.data_processor.processed_data_multi:
                data_to_send = self.data_processor.processed_data_multi
            else:
                data_to_send = self.data_processor.processed_data
            self._send_data_to_php(data_to_send)
        else:
            self._send_data_with_duplicates_removed(option)
    
    def _send_data_with_duplicates_removed(self, strategy):
        """Remove duplicates and send to PHP"""
        try:
            if hasattr(self.data_processor, 'duplicate_combinations') and self.data_processor.duplicate_combinations:
                dup_count = len(self.data_processor.duplicate_combinations)
                self.progress_manager.start(100, f"Removing {dup_count} duplicates...")
            elif self.data_processor.duplicates:
                dup_count = len(self.data_processor.duplicates)
                self.progress_manager.start(100, f"Removing {dup_count} duplicates...")
            else:
                self.progress_manager.start(100, "Removing duplicates...")
            
            def process():
                try:
                    if hasattr(self.data_processor, 'duplicate_columns') and self.data_processor.duplicate_columns:
                        cleaned_data = self.data_processor.get_cleaned_data_multi_for_php(strategy)
                    else:
                        cleaned_data = self.data_processor.get_cleaned_data_for_php(strategy)
                    
                    self._send_data_to_php(cleaned_data)
                    
                except Exception as e:
                    error_msg = str(e)
                    self.root.after(0, lambda: self._send_failed(error_msg))
            
            thread = threading.Thread(target=process)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            self.progress_manager.stop()
            messagebox.showerror("Error", f"Failed to process: {str(e)}")
    
    def _send_data_to_php(self, data_to_send):
        """Import data with validation and user metadata"""
        endpoint = self.php_endpoint.get().strip()
        if not endpoint:
            self.progress_manager.stop()
            self.progress_manager.update_status("No endpoint configured")
            messagebox.showerror("Error", "Please configure an API endpoint in Settings tab")
            return
        
        if self.table_var.get() == "EGACE":
            target_value = "egace"
        else:
            target_value = "assessment_certificates"
        
        target_display = self.table_var.get()
        
        # Final validation before sending
        is_valid, message, missing_columns = self.validate_file_for_table(
            self.data_processor.dataframe,
            target_value
        )
        
        if not is_valid:
            if not messagebox.askyesno(
                "Table Mismatch Warning",
                f"The data may not be compatible with the {target_display} table.\n\n"
                f"Missing columns: {', '.join(missing_columns[:5])}\n\n"
                "Do you want to continue sending anyway?"
            ):
                return
        
        # Prepare import metadata with user information
        import_metadata = {
            'user_id': self.user_data.get('id', None),
            'user_email': self.user_data.get('email', None),
            'user_fullname': self.user_data.get('fullname', None),
            'username': self.user_data.get('username', None),
            'role': self.user_data.get('role', None),
            'filename': os.path.basename(self.file_path.get()) if self.file_path.get() else None,
            'target_table': target_value,
            'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
            'record_count': len(data_to_send)
        }
        
        # Add to data_processor file_info
        self.data_processor.file_info['import_metadata'] = import_metadata
        self.data_processor.file_info['user_id'] = self.user_data.get('id', None)
        
        self.log(f"📋 Import metadata prepared - User ID: {import_metadata.get('user_id')}, Records: {import_metadata.get('record_count')}")
        
        self.progress_manager.update_status(f"Sending {len(data_to_send)} records to {target_display}...")
        
        def send():
            try:
                if 'filename' not in self.data_processor.file_info:
                    self.data_processor.file_info['filename'] = os.path.basename(self.file_path.get())
                
                self.data_processor.file_info['target_table'] = target_value
                
                result = self.data_processor.send_to_php(endpoint, data_to_send)
                self.root.after(0, lambda: self._send_complete(result, len(data_to_send)))
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda: self._send_failed(error_msg))
        
        thread = threading.Thread(target=send)
        thread.daemon = True
        thread.start()
    
    def _send_raw_data_to_php(self):
        """Send raw dataframe data to PHP without duplicate analysis"""
        if self.data_processor.dataframe is None:
            messagebox.showerror("Error", "No data loaded")
            return
        
        data_to_send = []
        for _, row in self.data_processor.dataframe.iterrows():
            record = {}
            for col in self.data_processor.dataframe.columns:
                val = row[col]
                if pd.isna(val):
                    record[col] = ''
                else:
                    record[col] = str(val)
            data_to_send.append(record)
        
        self._send_data_to_php(data_to_send)
    
    def _send_complete(self, result, records_sent):
        """Handle successful send completion"""
        target_display = self.table_var.get()
        user_id = self.user_data.get('id', 'Unknown')
        
        if result['success']:
            self.progress_manager.complete(f"✓ Sent {records_sent} records to {target_display} successfully")
            messagebox.showinfo("Success", f"{result['message']}\n\nRecords sent: {records_sent}")
            self.log(f"✓ Data sent to {target_display}: {records_sent} records")
            
            if 'response' in result and result['response']:
                response = result['response']
                if isinstance(response, dict):
                    if 'records_processed' in response:
                        self.log(f"  Records processed by server: {response['records_processed']}")
                    if 'import_id' in response:
                        self.log(f"  Import ID: {response['import_id']}")
        else:
            self.progress_manager.stop()
            self.progress_manager.update_status("Send failed")
            messagebox.showerror("Error", result['message'])
            self.log(f"✗ Send failed to {target_display}: {result['message']}")
    
    def _send_failed(self, error_msg):
        """Handle send failure"""
        target_display = self.table_var.get()
        self.progress_manager.stop()
        self.progress_manager.update_status("Send failed")
        messagebox.showerror("Error", f"Send failed to {target_display}: {error_msg}")
        self.log(f"✗ Send failed to {target_display}: {error_msg}")
    
    def clear_data(self):
        """Clear all data"""
        self.data_processor = DataProcessor(progress_callback=self._handle_progress)
        self.file_path.set("")
        self.info_label.config(text="No file loaded")
        self.column_listbox.delete(0, tk.END)
        self.selected_listbox.delete(0, tk.END)
        self.selected_columns = []
        self.suggest_label.config(text="Load a file to see suggestions")
        self.results_text.delete(1.0, tk.END)
        self.progress_manager.reset()
        self.column_widths = {}
        self.column_display_names = {}
        self.column_reverse_lookup = {}
        self.raw_columns = []
        self.current_file_hash = None
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.tree["columns"] = []
        
        self.log("Data cleared")
    
    def log(self, message):
        """Add log message"""
        timestamp = time.strftime("%H:%M:%S")
        self.results_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.results_text.see(tk.END)