"""
Backend tabular import service — Excel and CSV upload handling.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.excel import SheetMapping, mapping_engine, tabular_reader
from app.excel.import_writers import TabularImportWriter


class TabularImportService:
    """Save uploads, validate format, preview rows, and map/import payloads."""

    def save_upload(self, file: UploadFile) -> tuple[str, str]:
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")

        try:
            tabular_reader.detect_format(file.filename)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        suffix = Path(file.filename).suffix.lower() or ".csv"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(file.file, tmp)
            return tmp.name, file.filename

    def validate_upload(self, file: UploadFile) -> dict[str, Any]:
        temp_path, filename = self.save_upload(file)
        try:
            result = tabular_reader.validate(temp_path, filename)
            return {
                "valid": result.valid,
                "file_type": result.file_type,
                "sheet_names": result.sheet_names,
                "file_size": result.file_size,
                "issues": [
                    {
                        "severity": issue.severity,
                        "message": issue.message,
                        "sheet": issue.sheet,
                        "row": issue.row,
                        "column": issue.column,
                    }
                    for issue in result.issues
                ],
            }
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            os.unlink(temp_path)

    def preview_upload(self, file: UploadFile) -> dict[str, Any]:
        temp_path, filename = self.save_upload(file)
        try:
            preview = tabular_reader.preview(temp_path, filename)
            return {
                "file_type": preview.file_type,
                "filename": preview.filename,
                "total_rows": preview.total_rows,
                "sheets": [
                    {
                        "name": sheet.name,
                        "headers": sheet.headers,
                        "row_count": sheet.row_count,
                        "sample_rows": sheet.sample_rows,
                    }
                    for sheet in preview.sheets
                ],
                "column_info": preview.validation_summary,
            }
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            os.unlink(temp_path)

    async def import_upload(
        self,
        db: AsyncSession,
        file: UploadFile,
        sheet_mappings: str,
        preview_only: bool = True,
    ) -> dict[str, Any]:
        temp_path, filename = self.save_upload(file)
        try:
            parsed_mappings = json.loads(sheet_mappings or "[]")
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid sheet_mappings JSON: {exc}") from exc

        try:
            document = tabular_reader.read(temp_path, filename)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            os.unlink(temp_path)

        mapped_rows: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []
        writer = TabularImportWriter(db)

        mapping_lookup = {
            mapping["sheet_name"]: mapping
            for mapping in parsed_mappings
            if isinstance(mapping, dict) and mapping.get("sheet_name")
        }

        for sheet in document.sheets:
            mapping_config = mapping_lookup.get(sheet.name)
            target_table = mapping_config.get("target_table") if mapping_config else None
            custom_field_mappings = mapping_config.get("field_mappings") if mapping_config else None

            if custom_field_mappings and target_table:
                mapping_engine.register_mapping(
                    SheetMapping(
                        sheet_name=sheet.name,
                        target_table=target_table,
                        field_mappings=custom_field_mappings,
                    )
                )

            for row_index, record in enumerate(sheet.records, start=2):
                if custom_field_mappings:
                    mapped = {
                        db_field: record.get(source_col)
                        for source_col, db_field in custom_field_mappings.items()
                        if source_col in record
                    }
                else:
                    mapped = mapping_engine.map_row(sheet.name, record) or record

                row_errors = mapping_engine.validate_row(sheet.name, mapped)
                if row_errors:
                    for message in row_errors:
                        errors.append({"sheet": sheet.name, "row": row_index, "message": message})
                    continue

                mapped_rows.append(
                    {
                        "sheet": sheet.name,
                        "target_table": target_table,
                        "row": row_index,
                        "data": mapped,
                    }
                )

        if preview_only:
            return {
                "status": "preview",
                "imported_rows": 0,
                "preview_rows": len(mapped_rows),
                "errors": errors,
                "preview_only": True,
                "file_type": document.file_type,
                "message": "Import preview generated successfully",
                "sample": mapped_rows[:5],
            }

        imported_rows = 0
        for row in mapped_rows:
            target_table = row.get("target_table")
            if not target_table:
                errors.append(
                    {
                        "sheet": row.get("sheet"),
                        "row": row.get("row"),
                        "message": "Missing target_table mapping",
                    }
                )
                continue

            success, error_message = await writer.persist_row(target_table, row["data"])
            if success:
                imported_rows += 1
            elif error_message:
                errors.append(
                    {
                        "sheet": row.get("sheet"),
                        "row": row.get("row"),
                        "message": error_message,
                    }
                )

        await db.commit()

        return {
            "status": "success" if imported_rows else "partial",
            "imported_rows": imported_rows,
            "skipped_rows": len(mapped_rows) - imported_rows,
            "errors": errors,
            "preview_only": False,
            "file_type": document.file_type,
            "message": f"Imported {imported_rows} row(s) into the database.",
        }


tabular_import_service = TabularImportService()

__all__ = ["TabularImportService", "tabular_import_service"]
