"""Excel import persistence and audit logging."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import UUID

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import ExcelImport, ExcelSheet
from app.services.audit import AuditService


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


async def start_excel_import(
    db: AsyncSession,
    *,
    original_filename: str,
    stored_filename: str,
    file_size: int,
    imported_by: Optional[UUID],
    sheet_count: int = 0,
    row_count: int = 0,
) -> ExcelImport:
    record = ExcelImport(
        filename=stored_filename,
        original_filename=original_filename,
        file_size=file_size,
        sheet_count=sheet_count,
        row_count=row_count,
        status="processing",
        imported_by=imported_by,
    )
    db.add(record)
    await db.flush()
    return record


async def attach_import_sheet(
    db: AsyncSession,
    import_id: int,
    sheet_name: str,
    row_count: int,
    sheet_index: int = 0,
) -> ExcelSheet:
    sheet = ExcelSheet(
        import_id=import_id,
        sheet_name=sheet_name,
        sheet_index=sheet_index,
        row_count=row_count,
    )
    db.add(sheet)
    await db.flush()
    return sheet


async def complete_excel_import(
    db: AsyncSession,
    import_record: ExcelImport,
    *,
    status: str,
    row_count: Optional[int] = None,
    error_message: Optional[str] = None,
) -> ExcelImport:
    import_record.status = status
    if row_count is not None:
        import_record.row_count = row_count
    if error_message:
        import_record.error_message = error_message[:500]
    import_record.completed_at = datetime.now(timezone.utc)
    await db.flush()
    return import_record


async def log_excel_import_audit(
    db: AsyncSession,
    *,
    user_id: Optional[UUID],
    import_id: int,
    action: str,
    summary: dict[str, Any],
    request: Optional[Request] = None,
    risk_score: float = 0.2,
) -> None:
    await AuditService.log_action(
        db=db,
        action=action,
        user_id=user_id,
        resource_type="excel_import",
        resource_id=str(import_id),
        new_values=summary,
        request=request,
        risk_score=risk_score,
    )


async def list_excel_imports(
    db: AsyncSession,
    *,
    limit: int = 50,
) -> list[ExcelImport]:
    result = await db.execute(
        select(ExcelImport).order_by(ExcelImport.imported_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


__all__ = [
    "start_excel_import",
    "attach_import_sheet",
    "complete_excel_import",
    "log_excel_import_audit",
    "list_excel_imports",
    "file_sha256",
]
