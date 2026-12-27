"""
Backend tabular import service — Excel and CSV upload handling.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import HTTPException, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.excel import SheetMapping, mapping_engine, tabular_reader
from app.excel.estate_tenant import resolve_import_estate_id
from app.excel.estate_workbook import parse_estate_workbook
from app.excel.estate_workbook_importer import EstateWorkbookImporter
from app.excel.import_audit import (
    attach_import_sheet,
    complete_excel_import,
    file_sha256,
    log_excel_import_audit,
    start_excel_import,
)
from app.excel.import_writers import TabularImportWriter
from app.excel.workbook_formulas import persist_sheet_formulas
from app.models.user import User


class TabularImportService:
    """Save uploads, validate format, preview rows, and map/import payloads."""

    MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB hard cap on uploaded spreadsheets
    UPLOAD_CHUNK_BYTES = 64 * 1024

    def save_upload(self, file: UploadFile) -> tuple[str, str]:
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")

        safe_filename = Path(file.filename).name
        try:
            tabular_reader.detect_format(safe_filename)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        suffix = Path(safe_filename).suffix.lower() or ".csv"
        total_bytes = 0
        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp_path = tmp.name
                while True:
                    chunk = file.file.read(self.UPLOAD_CHUNK_BYTES)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > self.MAX_UPLOAD_BYTES:
                        raise HTTPException(
                            status_code=413,
                            detail="Uploaded file exceeds maximum allowed size of 50 MB",
                        )
                    tmp.write(chunk)
            return tmp_path, safe_filename
        except Exception:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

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
        user_id: UUID | None = None,
        request: Request | None = None,
    ) -> dict[str, Any]:
        temp_path, filename = self.save_upload(file)
        file_size = os.path.getsize(temp_path)
        import_record = None
        if not preview_only and user_id is not None:
            import_record = await start_excel_import(
                db,
                original_filename=filename,
                stored_filename=Path(temp_path).name,
                file_size=file_size,
                imported_by=user_id,
            )
        try:
            parsed_mappings = json.loads(sheet_mappings or "[]")
        except json.JSONDecodeError as exc:
            os.unlink(temp_path)
            raise HTTPException(
                status_code=400, detail=f"Invalid sheet_mappings JSON: {exc}"
            ) from exc

        try:
            document = tabular_reader.read(temp_path, filename)
        except (ValueError, FileNotFoundError) as exc:
            if import_record:
                await complete_excel_import(
                    db, import_record, status="failed", error_message=str(exc)
                )
                await db.commit()
            os.unlink(temp_path)
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        if not preview_only and import_record is not None:
            import_record.sheet_count = len(document.sheets)
            await db.flush()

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
            os.unlink(temp_path)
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

        if import_record:
            final_status = (
                "completed"
                if imported_rows and not errors
                else ("partial" if imported_rows else "failed")
            )
            await complete_excel_import(
                db,
                import_record,
                status=final_status,
                row_count=imported_rows,
                error_message=f"{len(errors)} row error(s)" if errors else None,
            )
            await log_excel_import_audit(
                db,
                user_id=user_id,
                import_id=import_record.id,
                action="excel_import_tabular",
                summary={
                    "filename": filename,
                    "imported_rows": imported_rows,
                    "skipped_rows": len(mapped_rows) - imported_rows,
                    "error_count": len(errors),
                    "file_type": document.file_type,
                },
                request=request,
            )

        os.unlink(temp_path)
        await db.commit()

        return {
            "status": "success" if imported_rows else "partial",
            "imported_rows": imported_rows,
            "skipped_rows": len(mapped_rows) - imported_rows,
            "errors": errors,
            "preview_only": False,
            "file_type": document.file_type,
            "import_id": import_record.id if import_record else None,
            "message": f"Imported {imported_rows} row(s) into the database.",
        }

    async def import_estate_workbook(
        self,
        db: AsyncSession,
        file: UploadFile | None = None,
        *,
        file_path: str | None = None,
        user_id: UUID | None = None,
        user: User | None = None,
        request: Request | None = None,
    ) -> dict[str, Any]:
        """Import consolidated member/plot/contribution workbook (Excel_files format)."""
        temp_path: str
        filename: str
        owns_temp = False

        if file_path:
            path = Path(file_path)
            if not path.is_file():
                raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
            temp_path = str(path)
            filename = path.name
        elif file:
            temp_path, filename = self.save_upload(file)
            owns_temp = True
        else:
            raise HTTPException(status_code=400, detail="Provide a file upload or file_path")

        file_size = os.path.getsize(temp_path)
        import_record = await start_excel_import(
            db,
            original_filename=filename,
            stored_filename=Path(temp_path).name,
            file_size=file_size,
            imported_by=user_id,
        )

        try:
            parsed = parse_estate_workbook(temp_path)
            estate_id = await resolve_import_estate_id(db, user)
            estate_code = (
                (settings.DEFAULT_ESTATE_CODE or "").strip().upper() if estate_id else None
            )

            sheet_record = await attach_import_sheet(
                db,
                import_record.id,
                parsed.sheet_name,
                len(parsed.rows),
            )
            import_record.sheet_count = 1
            import_record.row_count = len(parsed.rows)

            formula_cells = await persist_sheet_formulas(
                db,
                sheet_id=sheet_record.id,
                file_path=temp_path,
                sheet_name=parsed.sheet_name,
                min_row=parsed.header_row,
            )

            importer = EstateWorkbookImporter(
                db,
                estate_id=estate_id,
                estate_code=estate_code,
            )
            stats = await importer.import_parsed(parsed)
            stats["estate_id"] = estate_id
            stats["estate_code"] = estate_code
            stats["formula_cells_stored"] = formula_cells
            digest = file_sha256(temp_path)

            error_count = len(stats.get("errors", []))
            if stats.get("rows_processed", 0) == 0:
                status = "failed"
            elif error_count:
                status = "partial"
            else:
                status = "completed"

            await complete_excel_import(
                db,
                import_record,
                status=status,
                row_count=stats.get("rows_processed", 0),
                error_message=f"{error_count} row error(s)" if error_count else None,
            )
            # Nested transaction so audit schema drift cannot poison the import commit.
            try:
                async with db.begin_nested():
                    await log_excel_import_audit(
                        db,
                        user_id=user_id,
                        import_id=import_record.id,
                        action="excel_import_estate_workbook",
                        summary={
                            "filename": filename,
                            "sha256": digest,
                            "sheet_name": parsed.sheet_name,
                            **stats,
                        },
                        request=request,
                        risk_score=0.35,
                    )
            except Exception:
                pass
            await db.commit()

            return {
                "status": status,
                "import_id": import_record.id,
                "message": (
                    f"Estate workbook import {status}: "
                    f"{stats.get('rows_processed', 0)} plot row(s) processed."
                ),
                **stats,
            }
        except Exception as exc:
            await db.rollback()
            await complete_excel_import(db, import_record, status="failed", error_message=str(exc))
            try:
                async with db.begin_nested():
                    await log_excel_import_audit(
                        db,
                        user_id=user_id,
                        import_id=import_record.id,
                        action="excel_import_estate_workbook_failed",
                        summary={"filename": filename, "error": str(exc)},
                        request=request,
                        risk_score=0.5,
                    )
            except Exception:
                pass
            await db.commit()
            raise HTTPException(
                status_code=400,
                detail="Estate workbook import failed. Please verify the file format and try again.",
            ) from exc
        finally:
            if owns_temp:
                os.unlink(temp_path)

    def is_estate_workbook(self, filename: str) -> bool:
        """Heuristic: filename or standard consolidated sheets."""
        lower = (filename or "").lower()
        return "member contributions" in lower or "contrib status" in lower


tabular_import_service = TabularImportService()

__all__ = ["TabularImportService", "tabular_import_service"]
