"""
Tests for DataProcessor class
"""

import unittest
import pandas as pd
import os
import sys

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from processor import DataProcessor

class TestDataProcessor(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures"""
        self.processor = DataProcessor()
        # Create sample data
        self.sample_data = pd.DataFrame({
            'id': [1, 2, 3, 4, 5],
            'name': ['John', 'Jane', 'John', 'Alice', 'Jane'],
            'email': ['john@test.com', 'jane@test.com', 'john@test.com', 'alice@test.com', 'jane@test.com']
        })
    
    def test_find_duplicates(self):
        """Test duplicate detection"""
        duplicates = self.processor.find_duplicates(self.sample_data, 'name')
        
        # Should find duplicates for 'John' and 'Jane'
        self.assertIn('John', duplicates)
        self.assertIn('Jane', duplicates)
        self.assertEqual(len(duplicates['John']), 2)
        self.assertEqual(len(duplicates['Jane']), 2)
    
    def test_process_data(self):
        """Test data processing with duplicates"""
        processed = self.processor.process_data(self.sample_data, 'name')
        
        self.assertEqual(len(processed), 5)
        
        # Check duplicate flags
        john_records = [r for r in processed if r['name'] == 'John']
        jane_records = [r for r in processed if r['name'] == 'Jane']
        alice_records = [r for r in processed if r['name'] == 'Alice']
        
        self.assertTrue(all(r['is_duplicate'] for r in john_records))
        self.assertTrue(all(r['is_duplicate'] for r in jane_records))
        self.assertFalse(all(r['is_duplicate'] for r in alice_records))

if __name__ == '__main__':
    unittest.main()