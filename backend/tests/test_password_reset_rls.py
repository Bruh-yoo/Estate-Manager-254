from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_password_reset_token
from app.models.estate import Estate
from app.models.user import User


@pytest.mark.asyncio
async def test_reset_password_applies_token_estate_before_user_lookup(
    client: AsyncClient, db: AsyncSession, monkeypatch
):
    estate = Estate(name="Reset Scope Test", code=f"RESET-{uuid4().hex[:8]}")
    db.add(estate)
    await db.flush()
    user = User(
        email=f"reset-{uuid4().hex[:8]}@example.com",
        password_hash="not-used-in-reset-test",
        first_name="Reset",
        last_name="Scope",
        is_active=True,
        estate_id=estate.id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_password_reset_token(
        subject=str(user.id), expires_delta=timedelta(hours=1), estate_id=estate.id
    )
    observed = []

    from app.db.session import get_rls_estate_id
    from app.services import token_blacklist

    async def fake_blacklist_jti(jti: str, ttl: int) -> bool:
        return True

    async def fake_revoke_user_sessions(user_id: str) -> bool:
        return True

    from app.api.v1.endpoints import password_reset

    original_audit = password_reset.AuditService.log_action

    async def capture_audit(**kwargs):
        observed.append(get_rls_estate_id())
        return None

    monkeypatch.setattr(token_blacklist.blacklist_service, "blacklist_jti", fake_blacklist_jti)
    monkeypatch.setattr(
        token_blacklist.blacklist_service, "revoke_user_sessions", fake_revoke_user_sessions
    )
    monkeypatch.setattr(password_reset.AuditService, "log_action", capture_audit)
    monkeypatch.setattr(
        password_reset,
        "validate_password_against_nist_policy",
        lambda *args, **kwargs: _async_true(),
    )

    response = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "Valid-New-Password-94!"},
    )

    assert response.status_code == 200
    assert observed == [estate.id]
    assert original_audit is not None


async def _async_true():
    return True, None
