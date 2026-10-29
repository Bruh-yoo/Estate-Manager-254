"""Tests for consolidated estate Excel workbook parsing."""

from pathlib import Path

import pytest

from app.excel.estate_workbook import (
    ConsolidatedPlotRow,
    normalize_resident_flag,
    occupancy_type_for_row,
    plot_status_for_occupancy,
    parse_estate_workbook,
)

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


def test_resident_flag_mapping():
    assert normalize_resident_flag("R") == "resident"
    assert normalize_resident_flag("V") == "vacant"
    assert normalize_resident_flag("") == "non_resident"
    assert normalize_resident_flag(None) == "non_resident"


def test_occupancy_for_unsold_plot():
    row = ConsolidatedPlotRow(
        plot_number="242",
        owner_name="Silver Birch -Unsold/unallocated",
        old_160k_balance=0,
        service_charge_balance=0,
        new_160k_balance=0,
        total_amount_owing=0,
        resident="V",
    )
    assert occupancy_type_for_row(row) == "vacant"
    assert plot_status_for_occupancy("vacant") == "available"
    assert plot_status_for_occupancy("resident") == "occupied"


def test_parse_requires_consolidated_sheet(tmp_path):
    import openpyxl

    path = tmp_path / "empty.xlsx"
    wb = openpyxl.Workbook()
    wb.save(path)
    wb.close()
    with pytest.raises(ValueError, match="consolidated sheet"):
        parse_estate_workbook(path)
