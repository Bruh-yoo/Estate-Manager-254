#!/usr/bin/env python3
"""Assign SILVERBIRCH estate_id to rows created by Excel import (legacy null scope)."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select, update  # noqa: E402

from app.db.session import _get_session_factory  # noqa: E402
from app.models.estate import Estate  # noqa: E402
from app.models.finance import Contribution  # noqa: E402
from app.models.member import Member  # noqa: E402
from app.models.user import User  # noqa: E402


async def main() -> None:
    session_factory = _get_session_factory()
    async with session_factory() as db:
        estate = (
            await db.execute(select(Estate).where(Estate.code == "SILVERBIRCH"))
        ).scalar_one_or_none()
        if not estate:
            raise SystemExit("SILVERBIRCH estate not found — run seed_silverbirch.py first")

        eid = estate.id

        await db.execute(
            update(User)
            .where(User.email.like("plot.%@silverbirch.estate"))
            .where(User.estate_id.is_(None))
            .values(estate_id=eid)
        )
        await db.execute(
            update(User)
            .where(User.email.like("plot.%@estate-import.local"))
            .where(User.estate_id.is_(None))
            .values(estate_id=eid)
        )
        await db.execute(
            update(Member)
            .where(Member.member_number.like("P-%"))
            .where(Member.estate_id.is_(None))
            .values(estate_id=eid)
        )
        await db.execute(
            update(Contribution)
            .where(Contribution.reference_number.like("EXCEL-%"))
            .where(Contribution.estate_id.is_(None))
            .values(estate_id=eid)
        )
        await db.commit()
        print(f"Backfilled SILVERBIRCH estate_id={eid} on Excel-import users/members/contributions.")


if __name__ == "__main__":
    asyncio.run(main())
