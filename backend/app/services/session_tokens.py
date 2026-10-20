"""Issue JWT access tokens with estate + profile claims."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.user import User
from app.services.estate import EstateService
from app.services.user import UserService


async def create_access_token_for_user(
    db: AsyncSession,
    user: User,
    *,
    mfa_authenticated: bool = True,
    device_id: Optional[str] = None,
) -> str:
    user_service = UserService(db)
    permissions = await user_service.get_user_permissions(user.id)
    roles = [r.role.name for r in user.roles]

    estate_code: Optional[str] = None
    if user.estate_id:
        estate = await EstateService(db).get_by_id(user.estate_id)
        estate_code = estate.code if estate else None

    return create_access_token(
        subject=str(user.id),
        permissions=permissions,
        roles=roles,
        mfa_authenticated=mfa_authenticated,
        device_id=device_id,
        estate_id=user.estate_id,
        estate_code=estate_code,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
    )
