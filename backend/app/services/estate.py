"""Estate tenant service."""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.estate import Estate
from app.schemas.estate import (
    EstateBrandingResponse,
    EstateProfileResponse,
    EstateSettingsResponse,
)


def _default_branding(estate: Estate) -> dict[str, Any]:
    base = dict(estate.branding or {})
    logo = estate.logo_url or base.get("logo_url")
    return {
        "logo_url": logo,
        "logo_compact_url": base.get("logo_compact_url") or logo,
        "display_name": base.get("display_name") or estate.name,
        "tagline": base.get("tagline") or "Gated Community Platform",
        "colors": base.get("colors") or {},
    }


class EstateService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, estate_id: int) -> Optional[Estate]:
        result = await self.db.execute(select(Estate).where(Estate.id == estate_id))
        return result.scalar_one_or_none()

    async def get_by_code(self, code: str) -> Optional[Estate]:
        result = await self.db.execute(select(Estate).where(Estate.code == code))
        return result.scalar_one_or_none()

    def to_profile(self, estate: Estate) -> EstateProfileResponse:
        branding_raw = _default_branding(estate)
        settings_raw = dict(estate.settings or {})
        return EstateProfileResponse(
            id=estate.id,
            code=estate.code,
            name=estate.name,
            description=estate.description,
            is_active=estate.is_active,
            branding=EstateBrandingResponse(**branding_raw),
            settings=EstateSettingsResponse(
                finance=settings_raw.get("finance") or {},
                roles=settings_raw.get("roles") or {},
            ),
        )
