"""Tests for consolidated estate Excel workbook parsing."""

from pathlib import Path

import pytest

from app.excel.estate_workbook import parse_estate_workbook

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / (
    "Excel_files/Updated Member Contributions Position Ver2 as of 20220630 "
    "- Final Updated -With Interest (3).xlsx"
)


@pytest.mark.skipif(not WORKBOOK.is_file(), reason="Estate workbook not present in Excel_files")
def test_parse_consolidated_workbook_row_count():
    result = parse_estate_workbook(WORKBOOK)
    assert result.sheet_name.startswith("Consolidated Contrib Status")
    assert len(result.rows) >= 300
    first = result.rows[0]
    assert first.plot_number
    assert first.owner_name


def test_parse_requires_consolidated_sheet(tmp_path):
    import openpyxl

    path = tmp_path / "empty.xlsx"
    wb = openpyxl.Workbook()
    wb.save(path)
    wb.close()
    with pytest.raises(ValueError, match="consolidated sheet"):
        parse_estate_workbook(path)
