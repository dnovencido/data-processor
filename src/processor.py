"""
Data processing core functionality
"""

import pandas as pd
import requests
from typing import List, Dict, Any, Tuple
import os
import traceback
import re
import json
from datetime import datetime

class DataProcessor:
    def __init__(self, progress_callback=None):
        self.progress_callback = progress_callback
        self.dataframe = None
        self.processed_data = []
        self.processed_data_multi = []
        self.duplicates = {}
        self.duplicate_combinations = {}
        self.duplicate_column = None
        self.duplicate_columns = []
        self.file_info = {}
        
    def _update_progress(self, value: int, message: str = ""):
        """Update progress through callback"""
        if self.progress_callback:
            self.progress_callback(value, message)
    
    def _safe_str(self, value):
        """Safely convert any value to string"""
        if value is None:
            return ""
        try:
            if pd.isna(value):
                return ""
            return str(value).strip()
        except:
            return ""
    
    def _is_row_empty(self, row) -> bool:
        """Check if a row is empty"""
        try:
            values = []
            for val in row:
                if pd.isna(val):
                    values.append(None)
                else:
                    values.append(str(val).strip())
            
            non_empty = [v for v in values if v and v != '']
            return len(non_empty) == 0
        except:
            return False
    
    def read_file(self, file_path: str) -> Tuple[pd.DataFrame, Dict]:
        """Read CSV or Excel file with merged cell handling - now with empty row detection"""
        self._update_progress(0, f"Reading file: {os.path.basename(file_path)}")
        
        try:
            file_ext = os.path.splitext(file_path)[1].lower()
            file_info = {
                'filename': os.path.basename(file_path),
                'path': file_path,
                'format': file_ext,
                'headers_detected': [],
                'row_count': 0,
                'column_count': 0
            }
            
            # Read based on file type
            if file_ext in ['.xlsx', '.xls']:
                try:
                    from openpyxl import load_workbook
                    wb = load_workbook(file_path, data_only=True)
                    ws = wb.active
                    
                    max_col = ws.max_column
                    print(f"Excel has {ws.max_row} rows and {max_col} columns")
                    
                    # Count merged cells
                    merged_count = 0
                    if hasattr(ws, 'merged_cells') and ws.merged_cells:
                        try:
                            merged_count = len(ws.merged_cells) if hasattr(ws.merged_cells, '__len__') else 0
                        except:
                            for merged_range in ws.merged_cells.ranges:
                                merged_count += 1
                    
                    print(f"Found {merged_count} merged cell ranges")
                    
                    # Read raw data without headers
                    df_raw = pd.read_excel(file_path, header=None)
                    
                    # Ensure we have all columns
                    if len(df_raw.columns) < max_col:
                        for i in range(len(df_raw.columns), max_col):
                            df_raw[i] = pd.NA
                    
                    # ===== NEW: Detect if first row is empty =====
                    first_row_empty = True
                    if len(df_raw) > 0:
                        row0 = df_raw.iloc[0]
                        for val in row0:
                            if not pd.isna(val) and str(val).strip() != '':
                                first_row_empty = False
                                break
                    
                    print(f"First row empty: {first_row_empty}")
                    
                    # Determine where headers are
                    if first_row_empty:
                        # Row 0 is empty, headers are in row 1 (index 1)
                        header_row_index = 1
                        # Data starts at row 2 (index 2)
                        data_start_row = 2
                        print("Using row 2 as headers (row 1 was empty)")
                    else:
                        # Row 0 has data, headers are in row 0 (index 0)
                        header_row_index = 0
                        # Data starts at row 1 (index 1)
                        data_start_row = 1
                        print("Using row 1 as headers (first row has data)")
                    
                    # Extract headers from the correct row
                    if len(df_raw) > header_row_index:
                        headers = []
                        for i in range(max_col):
                            if i < len(df_raw.iloc[header_row_index]) and not pd.isna(df_raw.iloc[header_row_index, i]) and str(df_raw.iloc[header_row_index, i]).strip() != '':
                                headers.append(str(df_raw.iloc[header_row_index, i]).strip())
                            else:
                                headers.append(f"Column_{i+1}")
                        
                        print(f"Created {len(headers)} headers from row {header_row_index + 1}")
                        
                        # Read with the correct header row
                        df = pd.read_excel(file_path, header=header_row_index)
                        
                        # Ensure all columns exist
                        if len(df.columns) < max_col:
                            for i in range(len(df.columns), max_col):
                                df[f"Column_{i+1}"] = pd.NA
                        
                        # Apply headers
                        if len(headers) == len(df.columns):
                            df.columns = headers
                        else:
                            generic_headers = [f"Column_{i+1}" for i in range(len(df.columns))]
                            df.columns = generic_headers
                        
                        # Remove the empty row from the beginning if it exists
                        if first_row_empty and len(df) > 0:
                            # Check if first row is all empty
                            first_row = df.iloc[0]
                            all_empty = True
                            for val in first_row:
                                if not pd.isna(val) and str(val).strip() != '':
                                    all_empty = False
                                    break
                            if all_empty:
                                df = df.iloc[1:].reset_index(drop=True)
                                print("Removed empty first row from data")
                    else:
                        df = pd.read_excel(file_path, header=0)
                        generic_headers = [f"Column_{i+1}" for i in range(len(df.columns))]
                        df.columns = generic_headers
                    
                    wb.close()
                    
                except ImportError:
                    print("openpyxl not available, using pandas only")
                    # Try to detect empty first row using pandas
                    df_raw = pd.read_excel(file_path, header=None)
                    first_row_empty = True
                    if len(df_raw) > 0:
                        row0 = df_raw.iloc[0]
                        for val in row0:
                            if not pd.isna(val) and str(val).strip() != '':
                                first_row_empty = False
                                break
                    
                    if first_row_empty:
                        # Use row 1 (index 1) as headers
                        df = pd.read_excel(file_path, header=1)
                    else:
                        # Use row 0 as headers
                        df = pd.read_excel(file_path, header=0)
                    
                    # Clean column names
                    new_columns = []
                    for i, col in enumerate(df.columns):
                        col_str = str(col).strip()
                        if col_str == '' or col_str.startswith('Unnamed'):
                            new_columns.append(f"Column_{i+1}")
                        else:
                            new_columns.append(col_str)
                    df.columns = new_columns
                
                # Remove completely empty rows
                df = df.dropna(how='all')
                
                # Remove rows that are mostly empty (90% empty)
                threshold = 0.9
                empty_rows = []
                for idx, row in df.iterrows():
                    empty_count = sum(1 for val in row if pd.isna(val) or str(val).strip() == '')
                    if empty_count / len(row) >= threshold:
                        empty_rows.append(idx)
                
                if empty_rows:
                    df = df.drop(index=empty_rows)
                    print(f"Removed {len(empty_rows)} mostly empty rows")
                
                file_info['sheets'] = pd.ExcelFile(file_path).sheet_names
                
            elif file_ext == '.csv':
                # CSV handling remains the same
                encodings = ['utf-8', 'latin-1', 'cp1252']
                df = None
                for enc in encodings:
                    try:
                        df = pd.read_csv(file_path, encoding=enc, header=0)
                        file_info['encoding'] = enc
                        break
                    except:
                        continue
                if df is None:
                    df = pd.read_csv(file_path, header=0)
                
                new_columns = []
                for i, col in enumerate(df.columns):
                    col_str = str(col).strip()
                    if col_str == '' or col_str.startswith('Unnamed'):
                        new_columns.append(f"Column_{i+1}")
                    else:
                        new_columns.append(col_str)
                df.columns = new_columns
            
            else:
                raise ValueError(f"Unsupported format: {file_ext}")
            
            # Ensure we have at least 48 columns
            if len(df.columns) < 48:
                print(f"WARNING: Expected 48 columns but got {len(df.columns)}. Adding missing columns...")
                for i in range(len(df.columns), 48):
                    df[f"Column_{i+1}"] = pd.NA
                print(f"Now has {len(df.columns)} columns")
            
            # Clean column names - ensure no duplicates and no empty names
            new_columns = []
            seen = {}
            for i, col in enumerate(df.columns):
                col_str = str(col).strip()
                if col_str == '':
                    col_str = f"Column_{i+1}"
                if col_str in seen:
                    seen[col_str] += 1
                    col_str = f"{col_str}_{seen[col_str]}"
                else:
                    seen[col_str] = 1
                new_columns.append(col_str)
            df.columns = new_columns
            
            file_info['headers_detected'] = list(df.columns)
            file_info['row_count'] = len(df)
            file_info['column_count'] = len(df.columns)
            
            print(f"\n=== FILE READ COMPLETE ===")
            print(f"Rows: {len(df)}")
            print(f"Columns: {len(df.columns)}")
            print(f"Columns: {list(df.columns)[:10]}{'...' if len(df.columns) > 10 else ''}")
            
            self._update_progress(100, "File read successfully")
            return df, file_info
            
        except Exception as e:
            print(f"Error reading file: {e}")
            traceback.print_exc()
            raise Exception(f"Error reading file: {str(e)}")
    
    def suggest_duplicate_columns(self, df: pd.DataFrame) -> List[str]:
        """Suggest columns for duplicate detection"""
        suggestions = []
        common_columns = ['email', 'id', 'name', 'code', 'phone', 'customer', 'user',
                         'learner', 'reference', 'certificate', 'number', 'region', 
                         'province', 'city', 'address', 'last', 'first']
        
        for col in df.columns:
            col_lower = str(col).lower()
            for common in common_columns:
                if common in col_lower:
                    suggestions.append(col)
                    break
            
            # Also suggest columns with many unique values
            if col not in suggestions:
                try:
                    unique_count = df[col].nunique()
                    if unique_count > 1 and unique_count < len(df) * 0.9 and len(df) > 5:
                        suggestions.append(col)
                except:
                    pass
        
        # Remove duplicates and return top suggestions
        seen = set()
        unique_suggestions = []
        for col in suggestions:
            if col not in seen:
                seen.add(col)
                unique_suggestions.append(col)
        
        if unique_suggestions:
            return unique_suggestions[:5]
        return list(df.columns)[:5]
    
    def find_duplicates(self, df: pd.DataFrame, column_name: str) -> Dict[str, List[int]]:
        """Find duplicate values in a column"""
        if column_name not in df.columns:
            raise ValueError(f"Column '{column_name}' not found")
        
        self._update_progress(0, f"Finding duplicates in: {column_name}")
        
        # Convert to list of strings safely
        values = []
        for val in df[column_name]:
            if pd.isna(val):
                values.append(None)
            else:
                try:
                    values.append(str(val).strip())
                except:
                    values.append(None)
        
        # Find duplicates
        value_map = {}
        for idx, val in enumerate(values):
            if val is not None and val != '':
                if val in value_map:
                    value_map[val].append(idx)
                else:
                    value_map[val] = [idx]
        
        # Keep only duplicates
        duplicates = {}
        for val, positions in value_map.items():
            if len(positions) > 1:
                duplicates[val] = positions
        
        self._update_progress(100, f"Found {len(duplicates)} duplicate values")
        return duplicates
    
    def process_data(self, df: pd.DataFrame, duplicate_column: str) -> List[Dict]:
        """Process data and mark duplicates for single column"""
        self.duplicate_column = duplicate_column
        self.duplicate_columns = [duplicate_column]
        self.dataframe = df
        self.duplicates = self.find_duplicates(df, duplicate_column)
        
        processed = []
        for idx, row in df.iterrows():
            record = {}
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    record[col] = None
                else:
                    try:
                        record[col] = val
                    except:
                        record[col] = str(val)
            
            # Check if duplicate
            val = record.get(duplicate_column)
            is_dup = False
            dup_count = 0
            dup_positions = []
            
            if val is not None:
                try:
                    val_str = str(val).strip()
                    if val_str in self.duplicates:
                        is_dup = True
                        dup_count = len(self.duplicates[val_str])
                        dup_positions = [p + 2 for p in self.duplicates[val_str]]
                except:
                    pass
            
            record['_metadata'] = {
                'is_duplicate': is_dup,
                'duplicate_count': dup_count,
                'duplicate_positions': dup_positions,
                'row_index': idx + 2
            }
            processed.append(record)
        
        self.processed_data = processed
        return processed
    
    # ========== Multi-Column Methods ==========
    
    def find_duplicates_multi(self, df: pd.DataFrame, columns: List[str]) -> Dict[str, List[int]]:
        """Find duplicate combinations across multiple columns"""
        if not columns:
            raise ValueError("No columns specified")
        
        for col in columns:
            if col not in df.columns:
                raise ValueError(f"Column '{col}' not found")
        
        self._update_progress(0, f"Finding duplicates across {len(columns)} columns...")
        
        # Create a combined key for each row
        combined_keys = []
        for idx, row in df.iterrows():
            key_parts = []
            for col in columns:
                val = row[col]
                if pd.isna(val):
                    key_parts.append('__NULL__')
                else:
                    try:
                        key_parts.append(str(val).strip())
                    except:
                        key_parts.append('__ERROR__')
            combined_key = '|'.join(key_parts)
            combined_keys.append(combined_key)
        
        # Find duplicates
        key_map = {}
        for idx, key in enumerate(combined_keys):
            if key not in key_map:
                key_map[key] = [idx]
            else:
                key_map[key].append(idx)
        
        # Keep only duplicates
        duplicates = {}
        for key, positions in key_map.items():
            if len(positions) > 1:
                duplicates[key] = positions
        
        self._update_progress(100, f"Found {len(duplicates)} duplicate combinations")
        return duplicates
    
    def process_data_multi(self, df: pd.DataFrame, columns: List[str]) -> List[Dict]:
        """Process data and mark duplicates for multiple columns"""
        self.duplicate_columns = columns
        self.dataframe = df
        self.duplicate_combinations = self.find_duplicates_multi(df, columns)
        
        # Create a mapping of row indices to duplicate info
        row_duplicate_info = {}
        for combo, positions in self.duplicate_combinations.items():
            for pos in positions:
                row_duplicate_info[pos] = {
                    'combination': combo,
                    'count': len(positions),
                    'positions': [p + 2 for p in positions]
                }
        
        processed = []
        for idx, row in df.iterrows():
            record = {}
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    record[col] = None
                else:
                    try:
                        record[col] = val
                    except:
                        record[col] = str(val)
            
            # Check if this row is part of a duplicate combination
            dup_info = row_duplicate_info.get(idx, {})
            is_dup = idx in row_duplicate_info
            
            record['_metadata'] = {
                'is_duplicate': is_dup,
                'duplicate_count': dup_info.get('count', 0),
                'duplicate_positions': dup_info.get('positions', []),
                'duplicate_combination': dup_info.get('combination', ''),
                'row_index': idx + 2
            }
            processed.append(record)
        
        self.processed_data_multi = processed
        return processed
    
    def get_duplicate_summary(self) -> Dict:
        """Get duplicate summary for either single or multi-column"""
        if self.duplicate_combinations:
            # Multi-column mode
            total_occurrences = 0
            for positions in self.duplicate_combinations.values():
                total_occurrences += len(positions)
            
            return {
                'total_duplicate_values': len(self.duplicate_combinations),
                'total_duplicate_occurrences': total_occurrences,
                'total_unique_records': len(self.dataframe) - (total_occurrences - len(self.duplicate_combinations)),
                'column_names': self.duplicate_columns,
                'duplicate_examples': self._get_duplicate_examples_multi()
            }
        elif self.duplicates:
            # Single column mode
            total_occurrences = sum(len(v) for v in self.duplicates.values())
            
            return {
                'total_duplicate_values': len(self.duplicates),
                'total_duplicate_occurrences': total_occurrences,
                'total_unique_records': len(self.dataframe) - (total_occurrences - len(self.duplicates)),
                'column_name': self.duplicate_column,
                'duplicate_examples': self._get_duplicate_examples()
            }
        else:
            return {
                'total_duplicate_values': 0,
                'total_duplicate_occurrences': 0,
                'total_unique_records': len(self.dataframe) if self.dataframe is not None else 0,
                'column_name': self.duplicate_column if self.duplicate_column else "None",
                'column_names': self.duplicate_columns if self.duplicate_columns else []
            }
    
    def _get_duplicate_examples(self) -> Dict:
        """Get examples of duplicates for single column"""
        examples = {}
        for value, positions in list(self.duplicates.items())[:5]:
            row_examples = []
            for pos in positions[:3]:
                try:
                    row_data = self.dataframe.iloc[pos].to_dict()
                    truncated = {}
                    for k, v in row_data.items():
                        if pd.isna(v):
                            truncated[k] = "NULL"
                        elif isinstance(v, str) and len(v) > 50:
                            truncated[k] = v[:47] + "..."
                        else:
                            truncated[k] = str(v)
                    row_examples.append({
                        'row_index': pos + 2,
                        'data': truncated
                    })
                except:
                    pass
            if row_examples:
                examples[value] = row_examples
        return examples
    
    def _get_duplicate_examples_multi(self) -> Dict:
        """Get examples of duplicates for multiple columns"""
        examples = {}
        for combo, positions in list(self.duplicate_combinations.items())[:5]:
            row_examples = []
            for pos in positions[:3]:
                try:
                    row_data = self.dataframe.iloc[pos].to_dict()
                    truncated = {}
                    for k, v in row_data.items():
                        if pd.isna(v):
                            truncated[k] = "NULL"
                        elif isinstance(v, str) and len(v) > 50:
                            truncated[k] = v[:47] + "..."
                        else:
                            truncated[k] = str(v)
                    row_examples.append({
                        'row_index': pos + 2,
                        'data': truncated
                    })
                except:
                    pass
            if row_examples:
                # Format the combo key for display
                combo_parts = combo.split('|')
                display_combo = ', '.join([f"{self.duplicate_columns[i]}:{part}" for i, part in enumerate(combo_parts)])
                examples[display_combo] = row_examples
        return examples
    
    def remove_duplicates(self, strategy: str = "keep_first") -> Tuple[pd.DataFrame, int]:
        """Remove duplicates based on strategy (single column)"""
        if self.dataframe is None:
            raise ValueError("No data loaded")
        if not self.duplicate_column:
            raise ValueError("No duplicate column selected")
        if not self.duplicates:
            raise ValueError("No duplicates found")
        
        original_count = len(self.dataframe)
        
        if strategy == "keep_first":
            cleaned = self.dataframe.drop_duplicates(subset=[self.duplicate_column], keep='first')
        elif strategy == "keep_last":
            cleaned = self.dataframe.drop_duplicates(subset=[self.duplicate_column], keep='last')
        elif strategy == "remove_all":
            dup_values = set(self.duplicates.keys())
            keep_indices = []
            for idx, row in self.dataframe.iterrows():
                val = row[self.duplicate_column]
                if pd.isna(val):
                    keep_indices.append(idx)
                else:
                    try:
                        if str(val).strip() not in dup_values:
                            keep_indices.append(idx)
                    except:
                        keep_indices.append(idx)
            cleaned = self.dataframe.loc[keep_indices]
        else:
            raise ValueError(f"Unknown strategy: {strategy}")
        
        removed = original_count - len(cleaned)
        return cleaned, removed
    
    def remove_duplicates_multi(self, strategy: str = "keep_first") -> Tuple[pd.DataFrame, int]:
        """Remove duplicates based on strategy (multiple columns)"""
        if self.dataframe is None:
            raise ValueError("No data loaded")
        if not self.duplicate_columns:
            raise ValueError("No duplicate columns selected")
        if not self.duplicate_combinations:
            raise ValueError("No duplicates found")
        
        original_count = len(self.dataframe)
        
        if strategy == "keep_first":
            # Keep first occurrence of each duplicate combination
            cleaned = self.dataframe.drop_duplicates(subset=self.duplicate_columns, keep='first')
        elif strategy == "keep_last":
            # Keep last occurrence of each duplicate combination
            cleaned = self.dataframe.drop_duplicates(subset=self.duplicate_columns, keep='last')
        elif strategy == "remove_all":
            # Remove all rows that are part of any duplicate combination
            all_dup_indices = set()
            for positions in self.duplicate_combinations.values():
                all_dup_indices.update(positions)
            
            keep_indices = [i for i in range(original_count) if i not in all_dup_indices]
            cleaned = self.dataframe.loc[keep_indices]
        else:
            raise ValueError(f"Unknown strategy: {strategy}")
        
        removed = original_count - len(cleaned)
        return cleaned, removed
    
    def get_cleaned_data_for_php(self, strategy: str = "keep_first") -> List[Dict]:
        """Get cleaned data (with duplicates removed) ready for PHP transmission (single column)"""
        cleaned_df, removed_count = self.remove_duplicates(strategy)
        cleaned_data = []
        
        for index, row in cleaned_df.iterrows():
            record = {}
            for col in cleaned_df.columns:
                val = row[col]
                if pd.isna(val):
                    record[col] = ''
                else:
                    try:
                        record[col] = str(val)
                    except:
                        record[col] = ''
            cleaned_data.append(record)
        
        return cleaned_data
    
    def get_cleaned_data_multi_for_php(self, strategy: str = "keep_first") -> List[Dict]:
        """Get cleaned data (with duplicates removed) ready for PHP transmission (multiple columns)"""
        cleaned_df, removed_count = self.remove_duplicates_multi(strategy)
        cleaned_data = []
        
        for index, row in cleaned_df.iterrows():
            record = {}
            for col in cleaned_df.columns:
                val = row[col]
                if pd.isna(val):
                    record[col] = ''
                else:
                    try:
                        record[col] = str(val)
                    except:
                        record[col] = ''
            cleaned_data.append(record)
        
        return cleaned_data
    
    def export_data(self, df: pd.DataFrame, path: str, format: str = "csv") -> bool:
        """Export data to file"""
        try:
            if format == "csv":
                df.to_csv(path, index=False)
            elif format == "excel":
                df.to_excel(path, index=False)
            return True
        except Exception as e:
            raise Exception(f"Export failed: {str(e)}")
    
    def send_to_php(self, endpoint: str, data: List[Dict]) -> Dict:
        """Send data to API endpoint with target table information and import metadata"""
        try:
            # Get target table from file_info (set by GUI)
            target_table = self.file_info.get('target_table', 'egace')
            
            # Map GUI table names to database table names
            table_mapping = {
                'egace': 'records',
                'assessment_certificates': 'assessment_certificates'
            }
            
            db_table = table_mapping.get(target_table, 'records')
            
            # Get import metadata from file_info (set by GUI)
            import_metadata = self.file_info.get('import_metadata', {})
            
            # Prepare metadata with all information
            metadata = {
                'total_records': len(data),
                'timestamp': datetime.now().isoformat(),
                'source_file': self.file_info.get('filename', 'unknown'),
                'target_table': db_table,
                'import_metadata': import_metadata  # This contains user_id and other user info
            }
            
            # Also include user_id at the top level for easy access by PHP
            if import_metadata.get('user_id'):
                metadata['user_id'] = import_metadata.get('user_id')
            if import_metadata.get('user_email'):
                metadata['user_email'] = import_metadata.get('user_email')
            
            # Prepare payload with target table information
            payload = {
                'data': data,
                'metadata': metadata
            }
            
            print(f"📤 Sending data to {endpoint}")
            print(f"📋 Target table: {db_table}")
            print(f"👤 User ID: {import_metadata.get('user_id', 'Not set')}")
            print(f"📊 Records: {len(data)}")
            
            # Send request
            response = requests.post(
                endpoint, 
                json=payload, 
                timeout=30,
                headers={'Content-Type': 'application/json'}
            )
            
            # Check response
            if response.status_code == 200:
                try:
                    result = response.json()
                    return {
                        'success': True,
                        'message': f'Sent {len(data)} records to {db_table} table',
                        'response': result
                    }
                except:
                    return {
                        'success': True,
                        'message': f'Sent {len(data)} records to {db_table} table',
                        'response': {'raw': response.text}
                    }
            else:
                return {
                    'success': False,
                    'message': f'HTTP {response.status_code}: {response.text[:200]}'
                }
                
        except requests.exceptions.ConnectionError:
            return {'success': False, 'message': 'Connection error - PHP server not reachable'}
        except requests.exceptions.Timeout:
            return {'success': False, 'message': 'Connection timeout - server took too long to respond'}
        except Exception as e:
            print(f"Error in send_to_php: {e}")
            traceback.print_exc()
            return {'success': False, 'message': str(e)}