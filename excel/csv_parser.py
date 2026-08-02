"""
CSV parser for Estate Manager tabular imports.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from .models import TabularSheet


class CSVParser:
    """Parse CSV files into a normalized tabular sheet."""

    ENCODINGS = ("utf-8-sig", "utf-8", "latin-1")

    def read(self, file_path: str, sheet_name: str | None = None) -> TabularSheet:
        path = Path(file_path)
        name = sheet_name or path.stem or "Sheet1"
        delimiter = self._detect_delimiter(path)
        encoding = self._detect_encoding(path)

        with path.open("r", encoding=encoding, newline="") as handle:
            reader = csv.reader(handle, delimiter=delimiter)
            rows = [self._normalize_row(row) for row in reader]

        if not rows:
            return TabularSheet(name=name, headers=[], rows=[], records=[], row_count=0)

        headers = self._normalize_headers(rows[0])
        data_rows = rows[1:]
        records = [self._row_to_record(headers, row) for row in data_rows if self._has_values(row)]

        string_rows = [headers] + [
            [self._stringify(record.get(header)) for header in headers]
            for record in records
        ]

        return TabularSheet(
            name=name,
            headers=headers,
            rows=string_rows,
            records=records,
            row_count=len(records),
        )

    def _detect_encoding(self, path: Path) -> str:
        for encoding in self.ENCODINGS:
            try:
                with path.open("r", encoding=encoding) as handle:
                    handle.read(4096)
                return encoding
            except UnicodeDecodeError:
                continue
        raise ValueError("Unable to decode CSV file. Use UTF-8 encoding.")

    def _detect_delimiter(self, path: Path) -> str:
        encoding = self._detect_encoding(path)
        with path.open("r", encoding=encoding, newline="") as handle:
            sample = handle.read(4096)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            return dialect.delimiter
        except csv.Error:
            return ","

    def _normalize_headers(self, headers: list[str]) -> list[str]:
        normalized: list[str] = []
        seen: dict[str, int] = {}
        for index, header in enumerate(headers, start=1):
            label = (header or "").strip() or f"column_{index}"
            count = seen.get(label, 0)
            if count:
                label = f"{label}_{count + 1}"
            seen[label] = count + 1
            normalized.append(label)
        return normalized

    def _normalize_row(self, row: list[str]) -> list[str]:
        return [(cell or "").strip() for cell in row]

    def _has_values(self, row: list[str]) -> bool:
        return any(cell.strip() for cell in row)

    def _row_to_record(self, headers: list[str], row: list[str]) -> dict[str, Any]:
        record: dict[str, Any] = {}
        for index, header in enumerate(headers):
            value = row[index].strip() if index < len(row) else ""
            record[header] = value or None
        return record

    def _stringify(self, value: Any) -> str:
        if value is None:
            return ""
        return str(value)


csv_parser = CSVParser()

__all__ = ["CSVParser", "csv_parser"]
