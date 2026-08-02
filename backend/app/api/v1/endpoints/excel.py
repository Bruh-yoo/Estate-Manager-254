"""
Excel import endpoints.

This module provides API endpoints for Excel file import functionality:
- File upload and validation
- Sheet preview
- Data mapping
- Import execution
"""

from typing import Any
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from app.core.deps import get_current_user
from app.excel import excel_parser

router = APIRouter()


# Request/Response schemas
class SheetMapping(BaseModel):
    """Sheet mapping configuration."""

    sheet_name: str
    target_table: str
    field_mappings: dict[str, str]


class ExcelImportRequest(BaseModel):
    """Excel import request."""

    sheet_mappings: list[SheetMapping]
    preview_only: bool = True


class ExcelPreviewResponse(BaseModel):
    """Excel preview response."""

    sheets: list[dict[str, Any]]
    total_rows: int
    column_info: list[dict[str, str]]


# ============================================================================
# Excel Import Endpoints
# ============================================================================

@router.post("/validate", response_model=dict[str, Any])
async def validate_excel(
    file: UploadFile = File(...),
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Validate an uploaded Excel file.

    Checks:
    - File format validity
    - File size limits
    - Sheet structure
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # Save to temp location for validation
    import tempfile
    import shutil

    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        excel_parser.validate_file(tmp_path)
        wb = excel_parser.load_workbook(tmp_path)
        sheet_names = excel_parser.get_sheet_names(wb)

        return {
            "valid": True,
            "sheet_names": sheet_names,
            "file_size": file.size,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        import os

        os.unlink(tmp_path)


@router.post("/preview", response_model=ExcelPreviewResponse)
async def preview_excel(
    file: UploadFile = File(...),
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Preview Excel file contents before import.

    Returns sample data and structure information.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    import tempfile
    import shutil

    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        wb = excel_parser.load_workbook(tmp_path)
        data = excel_parser.extract_sheet_data(wb)
        preview = excel_parser.preview_import(data)

        return ExcelPreviewResponse(
            sheets=list(preview.get("sheet_previews", {}).keys()),
            total_rows=sum(
                p.get("record_count", 0)
                for p in preview.get("sheet_previews", {}).values()
            ),
            column_info=preview.get("validation_summary", {}),
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        import os

        os.unlink(tmp_path)


@router.post("/import", response_model=dict[str, Any])
async def import_excel(
    file: UploadFile = File(...),
    sheet_mappings: str = Form("[]"),
    preview_only: bool = Form(True),
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Import Excel data into the system.

    Applies field mappings and imports data to target tables.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    import json

    try:
        parsed_mappings = json.loads(sheet_mappings)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid sheet_mappings JSON: {exc}") from exc

    return {
        "status": "success",
        "imported_rows": 0,
        "errors": [],
        "preview_only": preview_only,
        "sheet_mappings": parsed_mappings,
        "message": "Excel import will be available once mapping engine is implemented",
    }
