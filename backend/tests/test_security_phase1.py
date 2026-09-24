import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.services.mfa import MFAService
from app.core.security import create_mfa_token, get_password_hash
from tests.conftest import TEST_USER_PASSWORD

@pytest.mark.asyncio
async def test_mfa_totp_flow(client: AsyncClient, db: AsyncSession, test_user: dict):
    """Test full TOTP MFA flow: setup -> verify -> login."""
    # 1. Assign admin role to user to trigger MFA enforcement
    from app.models.user import Role, UserRole
    result = await db.execute(select(Role).where(Role.name == "admin"))
    role = result.scalar_one_or_none()
    if not role:
        role = Role(id=2, name="admin", permissions={"admin": "all"})
        db.add(role)
        await db.flush()

    db.add(UserRole(user_id=test_user["id"], role_id=role.id))
    await db.commit()

    # 2. Login should return mfa_enrollment_required
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": TEST_USER_PASSWORD},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["mfa_enrollment_required"] is True
    mfa_token = data["data"]["mfa_token"]

    # 2. Setup MFA (needs authentication, but we use the test_user session if possible)
    # Since we are testing endpoints, we need a valid access token first.
    # Let's use a regular user for setup test if possible, or force setup for this user.

    # We'll use a manually authenticated client for setup.
    # The app requires mfa_authenticated=True in the token for privileged
    # (admin) roles, so we include it here to match the app's actual contract.
    from app.core.security import create_access_token
    access_token = create_access_token(
        subject=str(test_user["id"]), permissions=["admin"], mfa_authenticated=True
    )
    from tests.conftest import register_mfa_state_for

    await register_mfa_state_for(access_token)
    headers = {"Authorization": f"Bearer {access_token}"}

    response = await client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert response.status_code == 200
    setup_data = response.json()["data"]
    secret = setup_data["secret"]

    # 3. Verify MFA — regenerate the TOTP since time may have advanced
    import pyotp
    totp = pyotp.TOTP(secret)
    code = totp.now()

    response = await client.post(
        "/api/v1/auth/mfa/verify",
        headers=headers,
        json={"secret": secret, "code": code}
    )
    assert response.status_code == 200
    assert "backup_codes" in response.json()["data"]
    backup_codes = response.json()["data"]["backup_codes"]

    # 4. Login with MFA required
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": TEST_USER_PASSWORD},
    )
    assert response.status_code == 200
    assert response.json()["data"]["mfa_required"] is True
    login_mfa_token = response.json()["data"]["mfa_token"]

    # 5. Verify MFA Login
    code = totp.now()
    response = await client.post(
        "/api/v1/auth/mfa/login",
        json={"mfa_token": login_mfa_token, "code": code}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()["data"]

    # 6. Test Recovery Code
    # Re-login to get a new mfa_token
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": TEST_USER_PASSWORD},
    )
    rec_mfa_token = response.json()["data"]["mfa_token"]

    response = await client.post(
        "/api/v1/auth/mfa/recover",
        json={"mfa_token": rec_mfa_token, "backup_code": backup_codes[0]}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()["data"]

@pytest.mark.asyncio
async def test_mfa_enforcement_fail_closed(client: AsyncClient, db: AsyncSession, test_user: dict):
    """Verify that privileged accounts cannot access routes without MFA."""
    # Assign admin role
    from app.models.user import Role, UserRole
    result = await db.execute(select(Role).where(Role.name == "admin"))
    role = result.scalar_one_or_none()
    if not role:
        role = Role(id=2, name="admin", permissions={"admin": "all"})
        db.add(role)
        await db.flush()

    db.add(UserRole(user_id=test_user["id"], role_id=role.id))
    await db.commit()

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": TEST_USER_PASSWORD},
    )
    assert response.status_code == 200
    assert "access_token" not in response.json()["data"]
    assert response.json()["data"]["mfa_enrollment_required"] is True
