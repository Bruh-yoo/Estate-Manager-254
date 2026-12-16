#!/usr/bin/env python3
"""Apply migration 014 and flag SilverBirch temporary-password accounts.

Usage (from backend/ with DATABASE_URL set):

  python3 scripts/apply_must_change_password.py
"""

from __future__ import annotations

import asyncio
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


async def backfill() -> None:
    from sqlalchemy import select, text

    from app.core.default_passwords import known_default_passwords
    from app.core.security import verify_password
    from app.db.session import AsyncSessionLocal
    from app.models.user import User

    defaults = known_default_passwords()
    flagged = 0
    async with AsyncSessionLocal() as db:
        # Ensure columns exist (migration should have run)
        await db.execute(
            text(
                "SELECT must_change_password, default_password_prompts FROM users LIMIT 1"
            )
        )
        result = await db.execute(select(User))
        users = list(result.scalars().all())
        for user in users:
            if getattr(user, "must_change_password", False):
                continue
            # Flag accounts still using a known temporary password hash
            if any(verify_password(pw, user.password_hash) for pw in defaults):
                user.must_change_password = True
                user.default_password_prompts = 0
                flagged += 1
        await db.commit()
    print(f"Flagged {flagged} user(s) still on a temporary default password.")


def main() -> int:
    print("→ alembic upgrade head")
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=ROOT,
        check=False,
    )
    if proc.returncode != 0:
        return proc.returncode
    print("→ backfill must_change_password for default-password accounts")
    asyncio.run(backfill())
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
