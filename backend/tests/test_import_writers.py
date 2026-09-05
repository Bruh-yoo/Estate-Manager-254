"""Tests for tabular import writer helpers."""

from datetime import date
from decimal import Decimal

from app.excel.import_writers import _clean, _parse_date, _parse_decimal


def test_clean_strips_strings():
    assert _clean("  hello  ") == "hello"
    assert _clean("") is None
    assert _clean(None) is None


def test_parse_date_accepts_common_formats():
    assert _parse_date("2024-01-15") == date(2024, 1, 15)
    assert _parse_date("15/01/2024") == date(2024, 1, 15)
    assert _parse_date("") is None


def test_parse_decimal_handles_commas():
    assert _parse_decimal("1,234.50") == Decimal("1234.50")
    assert _parse_decimal(None) == Decimal("0")
    assert _parse_decimal("invalid", default=Decimal("9")) == Decimal("9")
