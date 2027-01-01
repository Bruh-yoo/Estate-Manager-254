"""
Parse the SilverBirch consolidated member contributions Excel workbook.

Primary data sheet: ``Consolidated Contrib Status (2)`` with a header row
containing ``PLOT`` and ``NAMES ON THE TITLE``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Literal

import openpyxl

OccupancyType = Literal["resident", "non_resident", "vacant"]

CONSOLIDATED_SHEET_NAMES = (
    "Consolidated Contrib Status (2)",
    "Consolidated Contrib Status",
)

HEADER_MARKERS = {"PLOT", "NAMES ON THE TITLE"}


@dataclass
class ConsolidatedPlotRow:
    plot_number: str
    owner_name: str
    old_160k_balance: Decimal
    service_charge_balance: Decimal
    new_160k_balance: Decimal
    total_amount_owing: Decimal
    zone: str | None = None
    resident: str | None = None
    plots_count: int | None = None
    remark: str | None = None
    source_sheet: str = ""
    source_row: int = 0


@dataclass
class EstateWorkbookParseResult:
    filename: str
    sheet_name: str
    header_row: int
    as_of_date: date | None = None
    rows: list[ConsolidatedPlotRow] = field(default_factory=list)
    parse_errors: list[str] = field(default_factory=list)


def _to_decimal(value: Any) -> Decimal:
    if value is None or value == "":
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    text = str(value).strip().replace(",", "")
    if not text:
        return Decimal("0")
    try:
        return Decimal(text)
    except InvalidOperation:
        return Decimal("0")


def _normalize_header(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _split_owner_name(full_name: str) -> tuple[str, str]:
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "Imported", "Member"
    if len(parts) == 1:
        return parts[0], "Member"
    return parts[0], " ".join(parts[1:])


def owner_name_parts(full_name: str) -> tuple[str, str]:
    """Public helper for member first/last name from title holder."""
    return _split_owner_name(full_name)


def synthetic_member_email(plot_number: str, *, estate_code: str | None = None) -> str:
    safe = "".join(ch for ch in plot_number if ch.isalnum() or ch in "-_")
    domain = (
        "silverbirch.estate"
        if (estate_code or "").upper() == "SILVERBIRCH"
        else "estate-import.local"
    )
    return f"plot.{safe or 'unknown'}@{domain}"


def member_number_for_plot(plot_number: str) -> str:
    return f"P-{plot_number}"


def is_unallocated_plot(owner_name: str | None) -> bool:
    """Estate-held plots (unsold / unallocated) in the consolidated sheet."""
    if not owner_name:
        return False
    lowered = owner_name.strip().lower()
    return "unsold" in lowered or "unallocated" in lowered


def normalize_resident_flag(raw: str | None) -> OccupancyType:
    """
    Map Excel ``Res?`` column to occupancy type.

    R = resident (lives on plot), V = vacant/unsold, blank = non-resident owner.
    """
    token = (raw or "").strip().upper()
    if token == "R":
        return "resident"
    if token == "V":
        return "vacant"
    return "non_resident"


def occupancy_type_for_row(row: ConsolidatedPlotRow) -> OccupancyType:
    """Derive occupancy from Res? and title-holder name."""
    if is_unallocated_plot(row.owner_name):
        return "vacant"
    return normalize_resident_flag(row.resident)


def plot_status_for_occupancy(occupancy: OccupancyType) -> str:
    """Plot registry status aligned with SilverBirch sold vs available inventory."""
    return "available" if occupancy == "vacant" else "occupied"


def zone_code_from_excel(zone: str | None) -> str | None:
    if not zone or not str(zone).strip():
        return None
    digits = "".join(ch for ch in str(zone).strip() if ch.isdigit())
    if not digits:
        return None
    return f"Z{digits}"


def plot_coordinates_payload(row: ConsolidatedPlotRow, occupancy: OccupancyType) -> dict[str, Any]:
    return {
        "occupancy_type": occupancy,
        "excel_res": (row.resident or "").strip().upper() or None,
        "zone": row.zone,
        "plots_held": row.plots_count,
        "source_sheet": row.source_sheet,
        "source_row": row.source_row,
    }


def member_address_for_row(row: ConsolidatedPlotRow) -> str:
    parts = [f"Plot {row.plot_number}"]
    if row.zone:
        parts.append(f"Zone {row.zone}")
    return ", ".join(parts)


def detect_consolidated_sheet(sheet_names: list[str]) -> str | None:
    for name in CONSOLIDATED_SHEET_NAMES:
        if name in sheet_names:
            return name
    return None


def find_header_row(worksheet, max_scan: int = 40) -> tuple[int, dict[str, int]]:
    for row_idx in range(1, max_scan + 1):
        headers: dict[str, int] = {}
        for col_idx, cell in enumerate(
            next(
                worksheet.iter_rows(min_row=row_idx, max_row=row_idx, values_only=True),
                (),
            ),
            start=0,
        ):
            label = _normalize_header(cell)
            if label:
                headers[label] = col_idx
        if "PLOT" in headers and "NAMES ON THE TITLE" in headers:
            return row_idx, headers
    raise ValueError("Could not locate consolidated sheet header row (PLOT / NAMES ON THE TITLE)")


def _cell(row: tuple[Any, ...], headers: dict[str, int], *names: str) -> Any:
    for name in names:
        idx = headers.get(name)
        if idx is not None and idx < len(row):
            return row[idx]
    return None


def parse_estate_workbook(file_path: str | Path) -> EstateWorkbookParseResult:
    path = Path(file_path)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        sheet_name = detect_consolidated_sheet(wb.sheetnames)
        if not sheet_name:
            raise ValueError(
                "Workbook missing consolidated sheet "
                f"(expected one of: {', '.join(CONSOLIDATED_SHEET_NAMES)})"
            )

        ws = wb[sheet_name]
        header_row, headers = find_header_row(ws)
        result = EstateWorkbookParseResult(
            filename=path.name,
            sheet_name=sheet_name,
            header_row=header_row,
        )

        for row_idx, row in enumerate(
            ws.iter_rows(min_row=header_row + 1, values_only=True),
            start=header_row + 1,
        ):
            plot_raw = _cell(row, headers, "PLOT")
            owner_raw = _cell(row, headers, "NAMES ON THE TITLE")
            if plot_raw in (None, ""):
                continue
            owner_name = _normalize_header(owner_raw)
            if not owner_name:
                result.parse_errors.append(f"Row {row_idx}: missing owner name for plot {plot_raw}")
                continue

            plot_number = str(plot_raw).strip()
            zone_val = _cell(row, headers, "Zone")
            zone = str(zone_val).strip() if zone_val not in (None, "") else None
            resident_val = _cell(row, headers, "Res?")
            resident = str(resident_val).strip() if resident_val not in (None, "") else None
            plots_count_raw = _cell(row, headers, "No of Plots")
            plots_count = int(plots_count_raw) if plots_count_raw not in (None, "") else None

            record = ConsolidatedPlotRow(
                plot_number=plot_number,
                owner_name=owner_name,
                old_160k_balance=_to_decimal(_cell(row, headers, "OLD 160K Balance")),
                service_charge_balance=_to_decimal(
                    _cell(row, headers, "Service Charge Contributions Balance")
                ),
                new_160k_balance=_to_decimal(_cell(row, headers, "New160K Balance")),
                total_amount_owing=_to_decimal(_cell(row, headers, "Total Amount Owing")),
                zone=zone,
                resident=resident,
                plots_count=plots_count,
                remark=_normalize_header(_cell(row, headers, "Remark")) or None,
                source_sheet=sheet_name,
                source_row=row_idx,
            )
            result.rows.append(record)

        return result
    finally:
        wb.close()


__all__ = [
    "CONSOLIDATED_SHEET_NAMES",
    "ConsolidatedPlotRow",
    "EstateWorkbookParseResult",
    "OccupancyType",
    "is_unallocated_plot",
    "member_address_for_row",
    "member_number_for_plot",
    "normalize_resident_flag",
    "occupancy_type_for_row",
    "owner_name_parts",
    "parse_estate_workbook",
    "plot_coordinates_payload",
    "plot_status_for_occupancy",
    "synthetic_member_email",
    "zone_code_from_excel",
]
