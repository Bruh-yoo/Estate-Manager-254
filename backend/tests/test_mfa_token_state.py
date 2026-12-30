import uuid
from unittest.mock import patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, decode_token
from app.models.estate import Estate
from app.models.user import Role, User, UserRole
from app.services.mfa_state import mfa_state_service
from app.services.session_tokens import create_access_token_for_user


@pytest.mark.asyncio
async def test_shared_issuer_marks_only_verified_mfa_tokens(db: AsyncSession):
    role = (await db.execute(select(Role).where(Role.name == "member"))).scalar_one_or_none()
    if role is None:
        role = Role(name="member", description="Member", is_system_role=True)
        db.add(role)
        await db.flush()

    estate = Estate(name="MFA State Test", code=f"MFA-{uuid.uuid4().hex[:8]}")
    db.add(estate)
    await db.flush()
    user = User(
        email=f"mfa_state_{uuid.uuid4().hex[:8]}@example.com",
        password_hash="test-only-not-used",
        first_name="Test",
        last_name="MFA State",
        is_active=True,
        estate_id=estate.id,
    )
    db.add(user)
    await db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    await db.commit()
    await db.refresh(user)

    async def issue(verified: bool) -> str:
        generated = create_access_token(
            subject=str(user.id),
            mfa_authenticated=verified,
            estate_id=user.estate_id,
        )
        with patch("app.services.session_tokens.create_access_token", return_value=generated):
            return await create_access_token_for_user(
                db,
                user,
                mfa_authenticated=verified,
                mfa_verified=verified,
            )

    plain = await issue(False)
    verified = await issue(True)
    plain_jti = str(decode_token(plain)["jti"])
    verified_jti = str(decode_token(verified)["jti"])

    assert not await mfa_state_service.is_mfa_authenticated(plain_jti)
    assert await mfa_state_service.is_mfa_authenticated(verified_jti)
    assert decode_token(verified)["estate_id"] == user.estate_id
