"""Authentication endpoint tests."""

import os

import pytest
from httpx import AsyncClient

# Test credentials loaded from environment with safe fallback for CI.
# Override TEST_USER_PASSWORD in your environment to use a different value.
TEST_USER_PASSWORD = os.getenv("TEST_USER_PASSWORD", "testpassword123")
TEST_REGISTER_PASSWORD = os.getenv("TEST_REGISTER_PASSWORD", "Reg1ster$ecure!")


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Test health check endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_root_endpoint(client: AsyncClient):
    """Test root endpoint."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    """Test user registration."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "password": TEST_REGISTER_PASSWORD,
            "first_name": "New",
            "last_name": "User",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "user_id" in data["data"]


@pytest.mark.asyncio
async def test_login_user(client: AsyncClient, test_user: dict):
    """Test user login."""
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": test_user["email"],
            "password": TEST_USER_PASSWORD,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "access_token" in data["data"]
    assert "refresh_token" in data["data"]
    from app.core.security import decode_token
    from app.services.mfa_state import mfa_state_service

    claims = decode_token(data["data"]["access_token"])
    assert claims["mfa_auth"] is False
    assert not await mfa_state_service.is_mfa_authenticated(claims["jti"])


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    """Test login with invalid credentials."""
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "nonexistent@example.com",
            "password": "wrongpassword",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_failure_does_not_raise_nameerror(client: AsyncClient):
    """F-02 regression: login failure branch must not raise NameError.

    Previously auth.py called logger.warning(...) without defining logger,
    so a failed login (user-not-found) crashed with NameError instead of
    returning 401. This test exercises the failure branch specifically.
    """
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "no-such-user@example.com",
            "password": "wrongpassword",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_wrong_password_does_not_raise_nameerror(client: AsyncClient, test_user: dict):
    """F-02 regression: wrong-password branch must not raise NameError."""
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": test_user["email"],
            "password": "definitely-wrong-password",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_mfa_recovery_failure_does_not_raise_nameerror(client: AsyncClient, db):
    """F-02 regression: MFA recovery failure branch must not raise NameError.

    Previously auth.py called logger.warning(...) in the mfa_recover failure
    path without a defined logger, crashing with NameError instead of 401.
    """
    import uuid

    from app.core.security import create_mfa_token, get_password_hash
    from app.models.user import User

    user = User(
        email=f"mfa_recover_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("testpassword123"),
        first_name="MFA",
        last_name="Recover",
        is_active=True,
        mfa_enabled=True,
        mfa_secret="JBSWY3DPEHPK3PXP",
        backup_codes={"codes": [get_password_hash("valid-backup-code")], "used": []},
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    mfa_token = create_mfa_token(str(user.id))

    response = await client.post(
        "/api/v1/auth/mfa/recover",
        json={
            "mfa_token": mfa_token,
            "backup_code": "wrongcode1",  # 10 chars, within 8-12 schema range
        },
    )
    assert response.status_code == 401
