#!/usr/bin/env python3
"""
Import all estate workbooks from ../Excel_files into the database.

Usage (from backend/):
  python scripts/import_excel_files.py
  python scripts/import_excel_files.py --file "../Excel_files/my.xlsx"
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.db.session import _get_session_factory  # noqa: E402
from app.excel.service import tabular_import_service  # noqa: E402


def discover_workbooks(explicit: str | None) -> list[Path]:
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise FileNotFoundError(path)
        return [path]
    folder = REPO_ROOT / "Excel_files"
    if not folder.is_dir():
        raise FileNotFoundError(f"Excel_files directory not found: {folder}")
    files = sorted(folder.glob("*.xlsx")) + sorted(folder.glob("*.xls"))
    if not files:
        raise FileNotFoundError(f"No Excel files in {folder}")
    return files


async def run_import(paths: list[Path]) -> list[dict]:
    results: list[dict] = []
    session_factory = _get_session_factory()
    async with session_factory() as db:
        for path in paths:
            print(f"Importing {path.name} ...")
            outcome = await tabular_import_service.import_estate_workbook(
                db,
                file_path=str(path),
                user_id=None,
                request=None,
            )
            results.append(outcome)
            print(json.dumps(outcome, indent=2, default=str))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Import Excel_files workbooks")
    parser.add_argument("--file", help="Single workbook path (default: all in Excel_files/)")
    parser.add_argument(
        "--provision-logins",
        action="store_true",
        help="After import, set Silverbirch2026! + member role on plot.* users",
    )
    args = parser.parse_args()
    paths = discover_workbooks(args.file)
    asyncio.run(run_import(paths))
    if args.provision_logins:
        import subprocess

        backfill = Path(__file__).resolve().parent / "backfill_excel_member_logins.py"
        print("\nProvisioning Excel member logins …")
        completed = subprocess.run([sys.executable, str(backfill)], cwd=str(BACKEND_ROOT))
        if completed.returncode != 0:
            return completed.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
