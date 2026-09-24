"""
Excel import endpoints.

Supports Excel (.xlsx, .xls) and CSV uploads for validation, preview, and import.
"""

from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.excel.service import tabular_import_service

router = APIRouter()


class SheetMapping(BaseModel):
    sheet_name: str
    target_table: str
    field_mappings: dict[str, str]


class SheetPreviewResponse(BaseModel):
    name: str
    headers: list[str]
    row_count: int
    sample_rows: list[list[str]]


class TabularPreviewResponse(BaseModel):
    file_type: str
    filename: str
    total_rows: int
    sheets: list[SheetPreviewResponse]
    column_info: dict[str, Any]


@router.post("/validate", response_model=dict[str, Any])
async def validate_tabular_file(
    file: UploadFile = File(...),
    _: Any = Depends(require_roles("admin", "superadmin")),
) -> Any:
    """Validate an uploaded Excel or CSV file. Admin/superadmin only."""
    return tabular_import_service.validate_upload(file)


@router.post("/preview", response_model=TabularPreviewResponse)
async def preview_tabular_file(
    file: UploadFile = File(...),
    _: Any = Depends(require_roles("admin", "superadmin")),
) -> Any:
    """Preview Excel or CSV contents before import. Admin/superadmin only."""
    return tabular_import_service.preview_upload(file)


@router.post("/import", response_model=dict[str, Any])
async def import_tabular_file(
    file: UploadFile = File(...),
    sheet_mappings: str = Form("[]"),
    preview_only: bool = Form(True),
    db: AsyncSession = Depends(get_db),
    _: Any = Depends(require_roles("admin", "superadmin")),
) -> Any:
    """Map and import Excel or CSV rows into the database. Admin/superadmin only."""
    return await tabular_import_service.import_upload(db, file, sheet_mappings, preview_only)
