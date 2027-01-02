"""Issue JWT access tokens with estate + profile claims."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, decode_token
from app.models.user import User
from app.services.estate import EstateService
from app.services.user import UserService


async def create_access_token_for_user(
    db: AsyncSession,
    user: User,
    *,
    mfa_authenticated: bool = True,
    mfa_verified: bool = False,
    device_id: str | None = None,
) -> str:
    user_service = UserService(db)
    permissions = await user_service.get_user_permissions(user.id)
    roles = [r.role.name for r in user.roles]

    estate_code: str | None = None
    if user.estate_id:
        estate = await EstateService(db).get_by_id(user.estate_id)
        estate_code = estate.code if estate else None

    access_token = create_access_token(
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

    if mfa_verified:
        from app.services.mfa_state import mfa_state_service

        token_jti = decode_token(access_token).get("jti")
        if not token_jti or not await mfa_state_service.set_mfa_state(str(token_jti), str(user.id)):
            raise RuntimeError("Unable to register MFA-authenticated access token")

    return access_token
