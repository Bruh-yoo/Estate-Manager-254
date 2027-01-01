"""Tests for Excel and CSV tabular reader."""

from __future__ import annotations

import csv
import sys
import tempfile
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from excel.tabular_reader import TabularReader  # noqa: E402


@pytest.fixture
def reader() -> TabularReader:
    return TabularReader(max_file_size_mb=1, preview_row_limit=3)


def test_detect_format_accepts_xlsx_csv_and_xls(reader: TabularReader):
    assert reader.detect_format("members.xlsx") == "xlsx"
    assert reader.detect_format("members.csv") == "csv"
    assert reader.detect_format("members.xls") == "xls"


def test_detect_format_rejects_unknown_extension(reader: TabularReader):
    with pytest.raises(ValueError, match="Unsupported file type"):
        reader.detect_format("members.pdf")


def test_read_csv_file(reader: TabularReader):
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(["Member No", "First Name", "Email"])
        writer.writerow(["MBR-001", "Jane", "jane@example.com"])
        writer.writerow(["MBR-002", "John", "john@example.com"])
        path = handle.name

    try:
        document = reader.read(path, "members.csv")
        assert document.file_type == "csv"
        assert len(document.sheets) == 1
        sheet = document.sheets[0]
        assert sheet.headers == ["Member No", "First Name", "Email"]
        assert sheet.row_count == 2
        assert sheet.records[0]["Member No"] == "MBR-001"
    finally:
        Path(path).unlink(missing_ok=True)


def test_read_xlsx_file(reader: TabularReader):
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as handle:
        path = handle.name

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Members"
    sheet.append(["Member No", "First Name"])
    sheet.append(["MBR-010", "Grace"])
    workbook.save(path)
    workbook.close()

    try:
        document = reader.read(path, "members.xlsx")
        assert document.file_type == "xlsx"
        assert document.sheet_names == ["Members"]
        assert document.total_rows == 1
        assert document.sheets[0].records[0]["First Name"] == "Grace"
    finally:
        Path(path).unlink(missing_ok=True)


def test_validate_flags_empty_sheet(reader: TabularReader):
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as handle:
        handle.write("Only Header\n")
        path = handle.name

    try:
        result = reader.validate(path, "empty.csv")
        assert result.file_type == "csv"
        assert result.valid is False
        assert any(issue.severity == "warning" for issue in result.issues)
    finally:
        Path(path).unlink(missing_ok=True)


def test_preview_returns_sample_rows(reader: TabularReader):
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(["A", "B"])
        writer.writerow(["1", "2"])
        writer.writerow(["3", "4"])
        writer.writerow(["5", "6"])
        path = handle.name

    try:
        preview = reader.preview(path, "sample.csv")
        assert preview.total_rows == 3
        assert preview.sheets[0].headers == ["A", "B"]
        assert len(preview.sheets[0].sample_rows) == 3
    finally:
        Path(path).unlink(missing_ok=True)
