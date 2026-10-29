"""
Excel import endpoints.

Supports Excel (.xlsx, .xls) and CSV uploads for validation, preview, and import.
"""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.excel.import_audit import list_excel_imports
from app.excel.service import tabular_import_service
from app.models.user import User

router = APIRouter()

EXCEL_IMPORT_ROLES = ("admin", "superadmin", "finance")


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


class ExcelImportHistoryItem(BaseModel):
    id: int
    original_filename: str
    file_size: Optional[int] = None
    sheet_count: Optional[int] = None
    row_count: Optional[int] = None
    status: str
    error_message: Optional[str] = None
    imported_at: Any
    completed_at: Any = None


@router.post("/validate", response_model=dict[str, Any])
async def validate_tabular_file(
    file: UploadFile = File(...),
    _: List[str] = Depends(require_roles(*EXCEL_IMPORT_ROLES)),
) -> Any:
    """Validate an uploaded Excel or CSV file. Admin/superadmin only."""
    return tabular_import_service.validate_upload(file)


@router.post("/preview", response_model=TabularPreviewResponse)
async def preview_tabular_file(
    file: UploadFile = File(...),
    _: List[str] = Depends(require_roles(*EXCEL_IMPORT_ROLES)),
) -> Any:
    """Preview Excel or CSV contents before import. Admin/superadmin only."""
    return tabular_import_service.preview_upload(file)


@router.post("/import", response_model=dict[str, Any])
async def import_tabular_file(
    request: Request,
    file: UploadFile = File(...),
    sheet_mappings: str = Form("[]"),
    preview_only: bool = Form(True),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles(*EXCEL_IMPORT_ROLES)),
) -> Any:
    """Map and import Excel or CSV rows into the database. Admin/superadmin only."""
    if (
        not preview_only
        and tabular_import_service.is_estate_workbook(file.filename or "")
    ):
        return await tabular_import_service.import_estate_workbook(
            db,
            file=file,
            user_id=current_user.id,
            user=current_user,
            request=request,
        )
    return await tabular_import_service.import_upload(
        db,
        file,
        sheet_mappings,
        preview_only,
        user_id=current_user.id,
        request=request,
    )


@router.post("/import-estate-workbook", response_model=dict[str, Any])
async def import_estate_workbook(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles(*EXCEL_IMPORT_ROLES)),
) -> Any:
    """Import consolidated member contributions workbook (plots, members, balances)."""
    return await tabular_import_service.import_estate_workbook(
        db,
        file=file,
        user_id=current_user.id,
        user=current_user,
        request=request,
    )


@router.get("/imports", response_model=list[ExcelImportHistoryItem])
async def get_excel_import_history(
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles(*EXCEL_IMPORT_ROLES)),
    limit: int = 50,
) -> Any:
    """List recent Excel imports for audit and reconciliation."""
    records = await list_excel_imports(db, limit=min(limit, 100))
    return [
        ExcelImportHistoryItem(
            id=r.id,
            original_filename=r.original_filename,
            file_size=r.file_size,
            sheet_count=r.sheet_count,
            row_count=r.row_count,
            status=r.status,
            error_message=r.error_message,
            imported_at=r.imported_at,
            completed_at=r.completed_at,
        )
        for r in records
    ]
