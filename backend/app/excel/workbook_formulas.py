"""Persist Excel formula cells for audit / traceability."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import openpyxl
from openpyxl.utils import get_column_letter
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import ExcelCell


def _cell_formula(cell: Any) -> Optional[str]:
    if getattr(cell, "data_type", None) == "f":
        value = cell.value
        if value is None:
            return None
        text = str(value)
        return text if text.startswith("=") else f"={text}"
    if isinstance(cell.value, str) and cell.value.startswith("="):
        return cell.value
    return None


async def persist_sheet_formulas(
    db: AsyncSession,
    *,
    sheet_id: int,
    file_path: str | Path,
    sheet_name: str,
    min_row: int = 1,
    max_row: Optional[int] = None,
    batch_size: int = 500,
) -> int:
    """Store formula text from a workbook sheet into excel_cells."""
    path = Path(file_path)
    wb = openpyxl.load_workbook(path, read_only=False, data_only=False)
    try:
        if sheet_name not in wb.sheetnames:
            return 0
        ws = wb[sheet_name]
        upper = max_row or ws.max_row or min_row
        stored = 0
        pending: list[ExcelCell] = []

        for row_idx in range(min_row, upper + 1):
            for col_idx in range(1, (ws.max_column or 1) + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                formula = _cell_formula(cell)
                if not formula:
                    continue
                displayed = cell.value
                if isinstance(displayed, str) and displayed.startswith("="):
                    displayed = None
                pending.append(
                    ExcelCell(
                        sheet_id=sheet_id,
                        row_number=row_idx,
                        column_number=col_idx,
                        cell_address=f"{get_column_letter(col_idx)}{row_idx}",
                        value=str(displayed) if displayed is not None else None,
                        formula=formula[:500],
                        data_type="formula",
                    )
                )
                if len(pending) >= batch_size:
                    db.add_all(pending)
                    await db.flush()
                    stored += len(pending)
                    pending.clear()

        if pending:
            db.add_all(pending)
            await db.flush()
            stored += len(pending)
        return stored
    finally:
        wb.close()


__all__ = ["persist_sheet_formulas"]
