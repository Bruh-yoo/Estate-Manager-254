#!/usr/bin/env python3
"""
Push SilverBirch tenant data + accounts to the Estate Manager backend.

Pipeline:
  1. alembic upgrade head
  2. seed_silverbirch.py          (staff logins)
  3. import_excel_files.py       (plots / members / contributions)
  4. backfill_excel_member_logins.py  (plot.* passwords + member role)
  5. export CSV into SilverBirch_accounts/

Usage (from backend/):
  python3 scripts/provision_silverbirch_backend.py
  python3 scripts/provision_silverbirch_backend.py --skip-import
  python3 scripts/provision_silverbirch_backend.py --file ../Excel_files/workbook.xlsx
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import os
import subprocess
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
ACCOUNTS_DIR = REPO_ROOT / "SilverBirch_accounts"
SCRIPTS = BACKEND_ROOT / "scripts"


def run(cmd: list[str], *, env: dict | None = None) -> None:
    print("\n→", " ".join(cmd))
    completed = subprocess.run(
        cmd,
        cwd=str(BACKEND_ROOT),
        env={**os.environ, **(env or {})},
        check=False,
    )
    if completed.returncode != 0:
        raise SystemExit(f"Command failed ({completed.returncode}): {' '.join(cmd)}")


async def export_plot_accounts_csv() -> Path:
    """Refresh SilverBirch_accounts/excel_plot_owner_accounts.csv from the DB."""
    sys.path.insert(0, str(BACKEND_ROOT))
    from sqlalchemy import text

    from app.db.session import _get_session_factory

    ACCOUNTS_DIR.mkdir(parents=True, exist_ok=True)
    out = ACCOUNTS_DIR / "excel_plot_owner_accounts.csv"
    password = os.environ.get("EXCEL_MEMBER_DEFAULT_PASSWORD", "Silverbirch2026!")

    sf = _get_session_factory()
    async with sf() as db:
        result = await db.execute(
            text(
                """
                SELECT u.email, u.first_name, u.last_name, m.member_number, m.status,
                       CASE WHEN u.is_active THEN 'yes' ELSE 'no' END AS login_enabled
                FROM users u
                LEFT JOIN members m ON m.id = u.id
                WHERE u.email LIKE 'plot.%@silverbirch.estate'
                ORDER BY
                  CASE WHEN m.member_number ~ '^P-[0-9]+$'
                       THEN (regexp_replace(m.member_number, '^P-', ''))::int
                       ELSE 999999 END,
                  u.email
                """
            )
        )
        rows = list(result.mappings())

    with out.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "email",
                "first_name",
                "last_name",
                "member_number",
                "member_status",
                "login_enabled",
                "password",
                "role",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "email": row["email"],
                    "first_name": row["first_name"] or "",
                    "last_name": row["last_name"] or "",
                    "member_number": row["member_number"] or "",
                    "member_status": row["status"] or "",
                    "login_enabled": row["login_enabled"],
                    "password": password,
                    "role": "member",
                }
            )

    active = sum(1 for r in rows if r["login_enabled"] == "yes")
    print(f"Exported {len(rows)} plot accounts ({active} login-enabled) → {out}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Provision SilverBirch estate + accounts into the backend"
    )
    parser.add_argument("--skip-migrate", action="store_true")
    parser.add_argument("--skip-seed", action="store_true")
    parser.add_argument("--skip-import", action="store_true")
    parser.add_argument("--skip-backfill", action="store_true")
    parser.add_argument("--skip-export", action="store_true")
    parser.add_argument("--file", help="Single Excel workbook path for import")
    args = parser.parse_args()

    print("=== SilverBirch backend provision ===")
    print(f"Repo: {REPO_ROOT}")
    print(f"Accounts pack: {ACCOUNTS_DIR}")

    if not args.skip_migrate:
        run([sys.executable, "-m", "alembic", "upgrade", "head"])

    if not args.skip_seed:
        run([sys.executable, str(SCRIPTS / "seed_silverbirch.py")])

    if not args.skip_import:
        cmd = [sys.executable, str(SCRIPTS / "import_excel_files.py")]
        if args.file:
            cmd.extend(["--file", args.file])
        run(cmd)

    if not args.skip_backfill:
        run([sys.executable, str(SCRIPTS / "backfill_excel_member_logins.py")])

    if not args.skip_export:
        asyncio.run(export_plot_accounts_csv())

    print("\n=== Provision complete ===")
    print("Staff password:     SilverBirch2026!")
    print("Excel member pass:  Silverbirch2026!")
    print(f"Account docs:       {ACCOUNTS_DIR / 'SilverBirch_Accounts.md'}")
    print(f"Word copy:          {ACCOUNTS_DIR / 'SilverBirch_Accounts.docx'}")
    print(f"CSV roster:         {ACCOUNTS_DIR / 'excel_plot_owner_accounts.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
