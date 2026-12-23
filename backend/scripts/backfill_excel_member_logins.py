#!/usr/bin/env python3
"""
Provision login credentials for Excel-imported SilverBirch plot owners.

- Sets a one-time password from EXCEL_MEMBER_DEFAULT_PASSWORD or generates a random
  per-user temporary password (never a shared hardcoded literal)
- Assigns the `member` role
- Activates users linked to active members; keeps vacant inventory users inactive

Usage (from backend/):
  EXCEL_MEMBER_DEFAULT_PASSWORD="<temp-pass>" python3 scripts/backfill_excel_member_logins.py
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select

from app.core.default_passwords import generate_temporary_password
from app.core.security import get_password_hash
from app.db.session import _get_session_factory
from app.models.member import Member
from app.models.user import Role, User, UserRole

CONFIGURED_PASSWORD = (os.environ.get("EXCEL_MEMBER_DEFAULT_PASSWORD") or "").strip()
EMAIL_PATTERN = "plot.%@silverbirch.estate"
# Staff seed accounts must never be overwritten by this backfill.
STAFF_EMAILS = {
    "admin@silverbirch.estate",
    "finance@silverbirch.estate",
    "board@silverbirch.estate",
    "security@silverbirch.estate",
    "resident@silverbirch.estate",
}


async def main() -> None:
    session_factory = _get_session_factory()
    shared_hash = get_password_hash(CONFIGURED_PASSWORD) if CONFIGURED_PASSWORD else None

    async with session_factory() as db:
        role_result = await db.execute(select(Role).where(Role.name == "member"))
        member_role = role_result.scalar_one_or_none()
        if not member_role:
            raise SystemExit("Role 'member' not found — run migrations / seed first")

        users_result = await db.execute(
            select(User).where(User.email.like("plot.%@silverbirch.estate"))
        )
        users = list(users_result.scalars().all())

        updated = 0
        roles_added = 0
        activated = 0
        deactivated = 0

        for user in users:
            if user.email in STAFF_EMAILS:
                continue

            member_result = await db.execute(select(Member).where(Member.id == user.id))
            member = member_result.scalar_one_or_none()
            is_active_member = bool(member and member.status == "active")

            user.password_hash = shared_hash or get_password_hash(generate_temporary_password())
            user.must_change_password = True
            user.default_password_prompts = 0
            user.is_verified = True
            user.failed_login_attempts = 0
            user.locked_until = None
            if is_active_member:
                if not user.is_active:
                    activated += 1
                user.is_active = True
            else:
                if user.is_active:
                    deactivated += 1
                user.is_active = False

            link = await db.execute(
                select(UserRole).where(
                    UserRole.user_id == user.id,
                    UserRole.role_id == member_role.id,
                )
            )
            if not link.scalar_one_or_none():
                db.add(UserRole(user_id=user.id, role_id=member_role.id))
                roles_added += 1

            updated += 1

        await db.commit()

        print("Excel member login backfill complete.")
        print(f"  Pattern: {EMAIL_PATTERN}")
        mode = "configured EXCEL_MEMBER_DEFAULT_PASSWORD" if CONFIGURED_PASSWORD else "unique random one-time password per user"
        print(f"  Credential mode: {mode} (must_change_password=True; plaintext omitted)")
        print(f"  Users updated: {updated}")
        print(f"  Member roles assigned: {roles_added}")
        print(f"  Activated: {activated}")
        print(f"  Deactivated (vacant/inactive): {deactivated}")


if __name__ == "__main__":
    asyncio.run(main())
