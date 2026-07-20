"""
Excel import module for Estate Manager.

This module provides Excel file parsing and import functionality for:
- Member data import
- Property data import
- Financial data import
- Budget data import
- Maintenance data import

Uses the full implementation from excel/parser.py and excel/mapping_engine.py
at the root level for actual Excel processing.
"""

import sys
import os
from pathlib import Path

# Add root excel module to path for full implementation
root_excel_path = Path(__file__).parent.parent.parent.parent / "excel"
if str(root_excel_path.resolve()) not in sys.path:
    sys.path.insert(0, str(root_excel_path.resolve()))

# Import from root excel module
try:
    from parser import ExcelParser, excel_parser
except ImportError:
    # Fallback stub implementation if root module not available
    class ExcelParser:
        """Excel file parser stub."""
        
        def validate_file(self, path):
            return True
        
        def load_workbook(self, path):
            return None
        
        def get_sheet_names(self, wb):
            return []
        
        def extract_sheet_data(self, wb):
            return {}
        
        def preview_import(self, data):
            return {"sheet_previews": {}, "validation_summary": {}}
    
    excel_parser = ExcelParser()
