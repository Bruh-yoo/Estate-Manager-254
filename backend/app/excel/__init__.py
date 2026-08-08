"""
Excel / CSV import module for Estate Manager backend.

Re-exports the root-level tabular reader and mapping engine.
"""

import sys
from pathlib import Path

root_excel_path = Path(__file__).parent.parent.parent.parent / "excel"
if str(root_excel_path.resolve()) not in sys.path:
    sys.path.insert(0, str(root_excel_path.resolve()))

try:
    from parser import ExcelParser, excel_parser
    from csv_parser import CSVParser, csv_parser
    from tabular_reader import (
        TabularReader,
        tabular_reader,
        ALLOWED_EXTENSIONS,
        ALLOWED_CONTENT_TYPES,
    )
    from mapping_engine import SheetMapping, SheetMappingEngine, mapping_engine
    from models import TabularDocument, TabularSheet, ValidationResult, DocumentPreview
except ImportError:
    class ExcelParser:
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
    csv_parser = None
    tabular_reader = None
    ALLOWED_EXTENSIONS = {".xlsx", ".csv"}
    ALLOWED_CONTENT_TYPES = set()
    SheetMapping = SheetMappingEngine = mapping_engine = None
    TabularDocument = TabularSheet = ValidationResult = DocumentPreview = None

__all__ = [
    "ExcelParser",
    "excel_parser",
    "CSVParser",
    "csv_parser",
    "TabularReader",
    "tabular_reader",
    "ALLOWED_EXTENSIONS",
    "ALLOWED_CONTENT_TYPES",
    "TabularDocument",
    "TabularSheet",
    "ValidationResult",
    "DocumentPreview",
    "SheetMapping",
    "SheetMappingEngine",
    "mapping_engine",
]
