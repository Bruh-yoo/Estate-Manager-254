"""Resolve estate tenant for Excel imports (SilverBirch default)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.estate import Estate
from app.models.user import User


async def resolve_import_estate_id(
    db: AsyncSession,
    user: User | None = None,
) -> int | None:
    if user and user.estate_id:
        return user.estate_id
    code = (settings.DEFAULT_ESTATE_CODE or "").strip().upper()
    if not code:
        return None
    result = await db.execute(select(Estate.id).where(Estate.code == code))
    return result.scalar_one_or_none()


async def resolve_import_estate_code(db: AsyncSession, estate_id: int | None) -> str | None:
    if not estate_id:
        return None
    result = await db.execute(select(Estate.code).where(Estate.id == estate_id))
    return result.scalar_one_or_none()


__all__ = ["resolve_import_estate_code", "resolve_import_estate_id"]
