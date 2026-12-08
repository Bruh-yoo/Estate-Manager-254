"""
Unified tabular reader for Excel (.xlsx, .xls) and CSV files.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .csv_parser import csv_parser
from .parser import excel_parser
from .models import (
    DocumentPreview,
    SheetPreview,
    TabularDocument,
    TabularFormat,
    TabularSheet,
    ValidationIssue,
    ValidationResult,
)

ALLOWED_EXTENSIONS: set[str] = {".xlsx", ".xls", ".csv"}
ALLOWED_CONTENT_TYPES: set[str] = {
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
    "text/csv",
    "application/csv",
    "text/plain",
}
MAX_IMPORT_ROWS = 50_000
MAX_IMPORT_COLS = 200
OLE2_MAGIC = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize leading spreadsheet formula triggers on CSV/Excel export."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


class TabularReader:
    """Validate, read, and preview Excel and CSV uploads."""

    def __init__(self, max_file_size_mb: int = 50, preview_row_limit: int = 5):
        self.max_file_size = max_file_size_mb * 1024 * 1024
        self.preview_row_limit = preview_row_limit

    def detect_format(self, filename: str) -> TabularFormat:
        suffix = Path(filename).suffix.lower()
        if suffix == ".csv":
            return "csv"
        if suffix == ".xls":
            return "xls"
        if suffix == ".xlsx":
            return "xlsx"
        raise ValueError(
            f"Unsupported file type '{suffix or 'unknown'}'. "
            "Accepted formats: .xlsx, .xls, .csv"
        )

    def validate(self, file_path: str, filename: str) -> ValidationResult:
        file_type = self.detect_format(filename)
        issues: list[ValidationIssue] = []

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        file_size = os.path.getsize(file_path)
        if file_size > self.max_file_size:
            raise ValueError(
                f"File exceeds maximum size of {self.max_file_size // (1024 * 1024)} MB"
            )
        if file_size == 0:
            raise ValueError("Uploaded file is empty")

        document = self.read(file_path, filename)
        if not document.sheets:
            issues.append(
                ValidationIssue(
                    severity="error",
                    message="No readable sheets or rows found in file",
                )
            )
        else:
            total_data_rows = 0
            for sheet in document.sheets:
                if not sheet.headers:
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            message="Sheet has no header row",
                            sheet=sheet.name,
                        )
                    )
                elif sheet.row_count == 0:
                    issues.append(
                        ValidationIssue(
                            severity="warning",
                            message="Sheet contains headers but no data rows",
                            sheet=sheet.name,
                        )
                    )
                total_data_rows += sheet.row_count

            # A file that only contains headers cannot be imported, so it is
            # considered invalid even though the sheet itself parsed cleanly.
            if total_data_rows == 0:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        message="File contains no data rows to import",
                    )
                )

        return ValidationResult(
            valid=not any(issue.severity == "error" for issue in issues),
            file_type=file_type,
            sheet_names=document.sheet_names,
            file_size=file_size,
            issues=issues,
        )

    def read(self, file_path: str, filename: str) -> TabularDocument:
        file_type = self.detect_format(filename)
        if file_type == "csv":
            sheet = csv_parser.read(file_path, sheet_name=Path(filename).stem or "Sheet1")
            return TabularDocument(file_type=file_type, filename=filename, sheets=[sheet])

        if file_type == "xls":
            return self._read_legacy_excel(file_path, filename)

        workbook = excel_parser.load_workbook(file_path)
        sheets: list[TabularSheet] = []
        for sheet_name in excel_parser.get_sheet_names(workbook):
            sheets.append(self._workbook_sheet_to_tabular(workbook, sheet_name))

        return TabularDocument(file_type=file_type, filename=filename, sheets=sheets)

    def preview(self, file_path: str, filename: str) -> DocumentPreview:
        document = self.read(file_path, filename)
        sheet_previews: list[SheetPreview] = []
        validation_summary: dict[str, Any] = {}

        for sheet in document.sheets:
            sample_rows = sheet.rows[1 : 1 + self.preview_row_limit]
            sheet_previews.append(
                SheetPreview(
                    name=sheet.name,
                    headers=sheet.headers,
                    row_count=sheet.row_count,
                    sample_rows=sample_rows,
                )
            )
            validation_summary[sheet.name] = {
                "headers": sheet.headers,
                "total_rows": sheet.row_count,
                "missing_fields": 0,
                "potential_issues": [],
            }

        return DocumentPreview(
            file_type=document.file_type,
            filename=document.filename,
            sheets=sheet_previews,
            total_rows=document.total_rows,
            validation_summary=validation_summary,
        )

    def _workbook_sheet_to_tabular(self, workbook: Any, sheet_name: str) -> TabularSheet:
        worksheet = workbook[sheet_name]
        if (worksheet.max_row or 0) > MAX_IMPORT_ROWS:
            raise ValueError(f"Sheet '{sheet_name}' exceeds maximum row limit ({MAX_IMPORT_ROWS})")
        if (worksheet.max_column or 0) > MAX_IMPORT_COLS:
            raise ValueError(f"Sheet '{sheet_name}' exceeds maximum column limit ({MAX_IMPORT_COLS})")
        raw_records = excel_parser._extract_sheet_values(worksheet)
        headers = list(raw_records[0].keys()) if raw_records else []
        if not headers:
            max_col = worksheet.max_column or 0
            headers = [
                str(worksheet.cell(row=1, column=col).value or f"column_{col}")
                for col in range(1, max_col + 1)
            ]

        string_rows = [headers]
        for record in raw_records:
            string_rows.append([self._stringify(record.get(header)) for header in headers])

        return TabularSheet(
            name=sheet_name,
            headers=headers,
            rows=string_rows,
            records=raw_records,
            row_count=len(raw_records),
        )

    def _read_legacy_excel(self, file_path: str, filename: str) -> TabularDocument:
        with open(file_path, "rb") as handle:
            if not handle.read(len(OLE2_MAGIC)).startswith(OLE2_MAGIC):
                raise ValueError("Invalid legacy .xls file: bad file signature")
        try:
            import pandas as pd
        except ImportError as exc:
            raise ValueError(
                "Legacy .xls files require pandas. Convert the file to .xlsx or .csv."
            ) from exc

        try:
            workbook = pd.read_excel(file_path, sheet_name=None, dtype=str)
        except Exception as exc:
            raise ValueError(
                "Unable to read .xls file. Convert it to .xlsx or .csv and retry."
            ) from exc

        sheets: list[TabularSheet] = []
        for sheet_name, frame in workbook.items():
            frame = frame.fillna("")
            headers = [str(col).strip() or f"column_{index + 1}" for index, col in enumerate(frame.columns)]
            records = [
                {header: (str(value).strip() or None) for header, value in row.items()}
                for row in frame.to_dict(orient="records")
            ]
            rows = [headers] + [
                [self._stringify(record.get(header)) for header in headers]
                for record in records
            ]
            sheets.append(
                TabularSheet(
                    name=str(sheet_name),
                    headers=headers,
                    rows=rows,
                    records=records,
                    row_count=len(records),
                )
            )

        return TabularDocument(file_type="xls", filename=filename, sheets=sheets)

    def _stringify(self, value: Any) -> str:
        if value is None:
            return ""
        return str(value)


tabular_reader = TabularReader()

__all__ = [
    "ALLOWED_EXTENSIONS",
    "ALLOWED_CONTENT_TYPES",
    "TabularReader",
    "tabular_reader",
]
