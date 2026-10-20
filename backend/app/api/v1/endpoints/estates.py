"""Estate tenant profile and branding."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.estate import EstateService

router = APIRouter()


@router.get("/me")
async def get_my_estate(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Return the authenticated user's estate profile and branding."""
    if not user.estate_id:
        raise HTTPException(status_code=404, detail="No estate assigned to this user")

    service = EstateService(db)
    estate = await service.get_by_id(user.estate_id)
    if not estate:
        raise HTTPException(status_code=404, detail="Estate not found")

    return {
        "status": "success",
        "estate": service.to_profile(estate).model_dump(),
    }


@router.get("/public/{code}")
async def get_public_estate_branding(
    code: str,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Public branding for login screens (no auth)."""
    service = EstateService(db)
    estate = await service.get_by_code(code.upper())
    if not estate or not estate.is_active:
        raise HTTPException(status_code=404, detail="Estate not found")

    profile = service.to_profile(estate)
    return {
        "status": "success",
        "estate": {
            "code": profile.code,
            "name": profile.name,
            "branding": profile.branding.model_dump(),
        },
    }
