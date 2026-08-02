"""
Shared types for tabular file import (Excel and CSV).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

TabularFormat = Literal["xlsx", "xls", "csv"]


@dataclass
class TabularSheet:
    """One sheet or CSV file represented as a table."""

    name: str
    headers: list[str]
    rows: list[list[str]]
    records: list[dict[str, Any]]
    row_count: int


@dataclass
class TabularDocument:
    """Parsed workbook or CSV file."""

    file_type: TabularFormat
    filename: str
    sheets: list[TabularSheet] = field(default_factory=list)

    @property
    def sheet_names(self) -> list[str]:
        return [sheet.name for sheet in self.sheets]

    @property
    def total_rows(self) -> int:
        return sum(sheet.row_count for sheet in self.sheets)


@dataclass
class ValidationIssue:
    severity: Literal["error", "warning"]
    message: str
    sheet: str | None = None
    row: int | None = None
    column: str | None = None


@dataclass
class ValidationResult:
    valid: bool
    file_type: TabularFormat
    sheet_names: list[str]
    file_size: int
    issues: list[ValidationIssue] = field(default_factory=list)


@dataclass
class SheetPreview:
    name: str
    headers: list[str]
    row_count: int
    sample_rows: list[list[str]]


@dataclass
class DocumentPreview:
    file_type: TabularFormat
    filename: str
    sheets: list[SheetPreview]
    total_rows: int
    validation_summary: dict[str, Any] = field(default_factory=dict)
