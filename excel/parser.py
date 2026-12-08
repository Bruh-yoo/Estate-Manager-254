"""
Excel workbook parser for Estate Manager.

This module provides parsing and extraction capabilities for Excel files
used in estate management data import.
"""

from typing import Any, Optional
from datetime import date, datetime
import os
import zipfile

import openpyxl
from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet


MAX_XLSX_ENTRIES = 250
MAX_XLSX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024  # 100 MB decompressed ceiling
MAX_XLSX_COMPRESSION_RATIO = 100
ZIP_MAGIC_PREFIXES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")


class ExcelParser:
    """
    Parser for Excel workbooks with support for multiple sheets.
    
    Handles:
    - Workbook reading and validation
    - Sheet extraction and mapping
    - Formula extraction
    - Data type inference
    - Large file handling
    """
    
    def __init__(self, max_file_size_mb: int = 50):
        self.max_file_size = max_file_size_mb * 1024 * 1024

    def _verify_xlsx_container(self, file_path: str) -> None:
        """Verify ZIP magic bytes and guard against zip-bombs or XXE declarations."""
        with open(file_path, "rb") as handle:
            magic = handle.read(4)
        if not any(magic.startswith(prefix) for prefix in ZIP_MAGIC_PREFIXES):
            raise ValueError("Invalid Excel file: bad file signature")

        try:
            with zipfile.ZipFile(file_path, "r") as zf:
                infos = zf.infolist()
                if len(infos) > MAX_XLSX_ENTRIES:
                    raise ValueError(
                        f"Excel archive contains too many entries ({len(infos)} > {MAX_XLSX_ENTRIES})"
                    )
                total_uncompressed = 0
                for info in infos:
                    total_uncompressed += info.file_size
                    if total_uncompressed > MAX_XLSX_UNCOMPRESSED_BYTES:
                        raise ValueError("Excel archive decompressed size exceeds safety limit")
                    if info.compress_size > 0 and (
                        info.file_size / info.compress_size
                    ) > MAX_XLSX_COMPRESSION_RATIO:
                        raise ValueError("Excel archive compression ratio exceeds safety limit")
                    if info.filename.lower().endswith((".xml", ".rels")) and info.file_size <= 2 * 1024 * 1024:
                        sample = zf.read(info.filename)[:4096].upper()
                        if b"<!ENTITY" in sample or b"<!DOCTYPE" in sample:
                            raise ValueError("Excel XML contains prohibited DOCTYPE or ENTITY declaration")
        except zipfile.BadZipFile as exc:
            raise ValueError(f"Invalid Excel file: corrupt archive ({exc})") from exc
    
    def validate_file(self, file_path: str) -> bool:
        """
        Validate an Excel file before processing.
        
        Args:
            file_path: Path to the Excel file
            
        Returns:
            True if file is valid and within size limits
        """
        # Check file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size > self.max_file_size:
            raise ValueError(f"File exceeds maximum size of {self.max_file_size} bytes")

        self._verify_xlsx_container(file_path)
        
        # Validate Excel format
        try:
            wb = openpyxl.load_workbook(file_path, read_only=True)
            wb.close()
            return True
        except Exception as e:
            raise ValueError(f"Invalid Excel file: {e}")
    
    def load_workbook(self, file_path: str) -> Workbook:
        """
        Load an Excel workbook for processing.
        
        Args:
            file_path: Path to the Excel file
            
        Returns:
            Loaded workbook object
        """
        self._verify_xlsx_container(file_path)
        return openpyxl.load_workbook(file_path, data_only=True)
    
    def get_sheet_names(self, workbook: Workbook) -> list[str]:
        """
        Get all sheet names from a workbook.
        
        Args:
            workbook: Excel workbook object
            
        Returns:
            List of sheet names
        """
        return workbook.sheetnames
    
    def extract_sheet_data(
        self,
        workbook: Workbook,
        sheet_name: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Extract data from a specific sheet or all sheets.
        
        Args:
            workbook: Excel workbook object
            sheet_name: Specific sheet to extract, or None for all
            
        Returns:
            Dictionary with sheet data and metadata
        """
        if sheet_name:
            sheets = [sheet_name]
        else:
            sheets = workbook.sheetnames
        
        result = {
            "sheets": {},
            "formulas": {},
            "metadata": {},
        }
        
        for name in sheets:
            worksheet = workbook[name]
            result["sheets"][name] = self._extract_sheet_values(worksheet)
            result["formulas"][name] = self._extract_sheet_formulas(worksheet)
            result["metadata"][name] = {
                "dimensions": f"{worksheet.dimensions}",
                "max_row": worksheet.max_row,
                "max_column": worksheet.max_column,
            }
        
        return result
    
    def _extract_sheet_values(self, worksheet: Worksheet) -> list[dict[str, Any]]:
        """
        Extract values from a worksheet as list of records.
        
        Args:
            worksheet: Excel worksheet object
            
        Returns:
            List of row dictionaries
        """
        data = []
        headers = []
        
        # Get headers from first row
        for col in range(1, worksheet.max_column + 1):
            cell_value = worksheet.cell(row=1, column=col).value
            headers.append(str(cell_value) if cell_value else f"column_{col}")
        
        # Extract data rows
        for row in range(2, worksheet.max_row + 1):
            row_data = {}
            for col, header in enumerate(headers, start=1):
                cell_value = worksheet.cell(row=row, column=col).value
                row_data[header] = self._convert_value(cell_value)
            data.append(row_data)
        
        return data
    
    def _extract_sheet_formulas(self, worksheet: Worksheet) -> list[dict[str, Any]]:
        """
        Extract formulas from a worksheet.
        
        Args:
            worksheet: Excel worksheet object
            
        Returns:
            List of formula definitions
        """
        formulas = []
        
        for row in range(1, worksheet.max_row + 1):
            for col in range(1, worksheet.max_column + 1):
                cell = worksheet.cell(row=row, column=col)
                if cell.data_type == "f":
                    formulas.append({
                        "cell": f"{cell.column_letter}{row}",
                        "formula": cell.value,
                    })
        
        return formulas
    
    def _convert_value(self, value: Any) -> Any:
        """
        Convert Excel value to appropriate Python type.
        
        Args:
            value: Raw Excel cell value
            
        Returns:
            Converted Python value
        """
        if value is None:
            return None
        
        # Handle dates
        if isinstance(value, date):
            return value.isoformat()

        # Handle datetime
        if isinstance(value, datetime):
            return value.isoformat()
        
        # Handle percentages
        if isinstance(value, openpyxl.formula.Tokenizer):
            return str(value)
        
        return value
    
    def preview_import(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Generate a preview of the import data.
        
        Args:
            data: Extracted sheet data
            
        Returns:
            Preview with validation summary
        """
        preview = {
            "total_sheets": len(data.get("sheets", {})),
            "sheet_previews": {},
            "validation_summary": {},
        }
        
        for sheet_name, sheet_data in data.get("sheets", {}).items():
            preview["sheet_previews"][sheet_name] = {
                "record_count": len(sheet_data),
                "sample_records": sheet_data[:3],  # First 3 records
            }
            preview["validation_summary"][sheet_name] = {
                "total_rows": len(sheet_data),
                "missing_fields": 0,
                "potential_issues": [],
            }
        
        return preview


# Global parser instance
excel_parser = ExcelParser()


__all__ = ["ExcelParser", "excel_parser"]