"""
F-05 regression tests: MFA enforcement for privileged roles.

Verifies that get_current_user blocks privileged users who do not have
mfa_auth=True in their token, regardless of whether mfa_enabled is True or False.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_privileged_user_without_mfa_flag_is_blocked(client: AsyncClient, db: AsyncSession):
    """F-05: A privileged user whose token lacks mfa_auth=True must get 403.

    This covers the gap where mfa_enabled=False was previously a pass-through.
    """
    import uuid

    # Create admin role
    from sqlalchemy import select

    from app.core.security import create_access_token, get_password_hash
    from app.models.user import Role, User, UserRole

    result = await db.execute(select(Role).where(Role.name == "admin"))
    role = result.scalar_one_or_none()
    if not role:
        role = Role(name="admin", description="Administrator", is_system_role=True)
        db.add(role)
        await db.flush()

    # Create a privileged user with mfa_enabled=False
    user = User(
        email=f"admin_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("adminpass123"),
        first_name="Admin",
        last_name="User",
        is_active=True,
        mfa_enabled=False,  # Not enrolled — was previously a bypass
    )
    db.add(user)
    await db.flush()

    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)

    # Issue a token WITHOUT mfa_auth=True (simulates a token issued before MFA)
    token_without_mfa = create_access_token(
        subject=str(user.id),
        mfa_authenticated=False,  # No MFA flag
    )

    # Any protected endpoint should return 403
    response = await client.get(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {token_without_mfa}"},
    )
    assert (
        response.status_code == 403
    ), f"Expected 403 for privileged user without mfa_auth, got {response.status_code}"
    assert (
        "MFA" in response.text or "mfa" in response.text.lower()
    ), "Expected MFA-related error message"


@pytest.mark.asyncio
async def test_privileged_user_with_mfa_flag_is_allowed(client: AsyncClient, db: AsyncSession):
    """F-05 happy path: A privileged user with mfa_auth=True must pass through normally."""
    import uuid

    from sqlalchemy import select

    from app.core.security import create_access_token, get_password_hash
    from app.models.user import Role, User, UserRole

    result = await db.execute(select(Role).where(Role.name == "admin"))
    role = result.scalar_one_or_none()
    if not role:
        role = Role(name="admin", description="Administrator", is_system_role=True)
        db.add(role)
        await db.flush()

    user = User(
        email=f"admin_mfa_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("adminpass123"),
        first_name="Admin",
        last_name="MFA",
        is_active=True,
        mfa_enabled=True,
    )
    db.add(user)
    await db.flush()

    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)

    # Issue a token WITH mfa_auth=True (normal post-MFA token)
    token_with_mfa = create_access_token(
        subject=str(user.id),
        mfa_authenticated=True,
    )

    # Simulate the completed MFA verification that records server-side state
    from tests.conftest import register_mfa_state_for

    await register_mfa_state_for(token_with_mfa)

    # Should not be blocked by MFA check (may get 403 for missing permissions, not MFA)
    response = await client.get(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {token_with_mfa}"},
    )
    # 200 = has permission, 403 = no members:read permission (not MFA block)
    # Either is acceptable — we just must NOT get a 403 with "MFA" in the message
    assert response.status_code != 401, "Should not be 401 (token is valid)"
    if response.status_code == 403:
        assert (
            "MFA" not in response.text
        ), "FAIL: privileged user with mfa_auth=True was blocked by MFA check"


@pytest.mark.asyncio
async def test_shared_access_token_issuer_registers_mfa_state(db: AsyncSession):
    import uuid
    from unittest.mock import patch

    from sqlalchemy import select

    from app.core.security import create_access_token, decode_token, get_password_hash
    from app.models.user import Role, User, UserRole
    from app.services.mfa_state import mfa_state_service
    from app.services.session_tokens import create_access_token_for_user

    role = (await db.execute(select(Role).where(Role.name == "admin"))).scalar_one_or_none()
    if role is None:
        role = Role(name="admin", description="Administrator", is_system_role=True)
        db.add(role)
        await db.flush()
    user = User(
        email=f"mfa_issuer_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("test-password-123"),
        first_name="MFA",
        last_name="Issuer",
        is_active=True,
        mfa_enabled=True,
    )
    db.add(user)
    await db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    await db.commit()
    await db.refresh(user)

    generated_token = create_access_token(subject=str(user.id), mfa_authenticated=True)
    with patch("app.services.session_tokens.create_access_token", return_value=generated_token):
        issued = await create_access_token_for_user(db, user, mfa_verified=True)

    issued_jti = decode_token(issued)["jti"]
    assert await mfa_state_service.is_mfa_authenticated(issued_jti)


@pytest.mark.asyncio
async def test_shared_access_token_issuer_does_not_mark_password_login_verified(
    db: AsyncSession,
):
    import uuid
    from unittest.mock import patch

    from sqlalchemy import select

    from app.core.security import create_access_token, decode_token, get_password_hash
    from app.models.user import Role, User, UserRole
    from app.services.mfa_state import mfa_state_service
    from app.services.session_tokens import create_access_token_for_user

    role = (await db.execute(select(Role).where(Role.name == "member"))).scalar_one_or_none()
    if role is None:
        role = Role(name="member", description="Member", is_system_role=True)
        db.add(role)
        await db.flush()
    user = User(
        email=f"plain_issuer_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("test-password-123"),
        first_name="Plain",
        last_name="Login",
        is_active=True,
    )
    db.add(user)
    await db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    await db.commit()
    await db.refresh(user)

    generated_token = create_access_token(subject=str(user.id), mfa_authenticated=False)
    with patch("app.services.session_tokens.create_access_token", return_value=generated_token):
        issued = await create_access_token_for_user(
            db, user, mfa_authenticated=False, mfa_verified=False
        )

    issued_jti = decode_token(issued)["jti"]
    assert not await mfa_state_service.is_mfa_authenticated(issued_jti)


@pytest.mark.asyncio
async def test_shared_access_token_issuer_registers_completed_mfa_state(db: AsyncSession):
    import uuid
    from unittest.mock import patch

    from sqlalchemy import select

    from app.core.security import create_access_token, decode_token, get_password_hash
    from app.models.user import Role, User, UserRole
    from app.services.mfa_state import mfa_state_service
    from app.services.session_tokens import create_access_token_for_user

    role = (await db.execute(select(Role).where(Role.name == "admin"))).scalar_one_or_none()
    if role is None:
        role = Role(name="admin", description="Administrator", is_system_role=True)
        db.add(role)
        await db.flush()
    user = User(
        email=f"mfa_state_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("test-password-123"),
        first_name="MFA",
        last_name="State",
        is_active=True,
        mfa_enabled=True,
    )
    db.add(user)
    await db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    await db.commit()
    await db.refresh(user)

    generated_token = create_access_token(subject=str(user.id), mfa_authenticated=True)
    with patch("app.services.session_tokens.create_access_token", return_value=generated_token):
        issued_token = await create_access_token_for_user(db, user, mfa_verified=True)

    issued_jti = decode_token(issued_token)["jti"]
    assert await mfa_state_service.is_mfa_authenticated(issued_jti)


@pytest.mark.asyncio
async def test_session_token_issuer_registers_only_verified_mfa_state(db: AsyncSession):
    import uuid
    from unittest.mock import patch

    from sqlalchemy import select

    from app.core.security import create_access_token, decode_token, get_password_hash
    from app.models.user import Role, User, UserRole
    from app.services.mfa_state import mfa_state_service
    from app.services.session_tokens import create_access_token_for_user

    role = (await db.execute(select(Role).where(Role.name == "member"))).scalar_one_or_none()
    if role is None:
        role = Role(name="member", description="Member", is_system_role=True)
        db.add(role)
        await db.flush()
    user = User(
        email=f"token-state-{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("test-password-123"),
        first_name="Token",
        last_name="State",
        is_active=True,
    )
    db.add(user)
    await db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    await db.commit()
    await db.refresh(user)

    async def issue(verified: bool) -> str:
        token = create_access_token(
            subject=str(user.id), mfa_authenticated=verified, estate_id=user.estate_id
        )
        with patch("app.services.session_tokens.create_access_token", return_value=token):
            return await create_access_token_for_user(
                db, user, mfa_authenticated=verified, mfa_verified=verified
            )

    plain_token = await issue(False)
    verified_token = await issue(True)
    plain_jti = str(decode_token(plain_token)["jti"])
    verified_jti = str(decode_token(verified_token)["jti"])
    assert not await mfa_state_service.is_mfa_authenticated(plain_jti)
    assert await mfa_state_service.is_mfa_authenticated(verified_jti)


@pytest.mark.asyncio
async def test_non_privileged_user_without_mfa_flag_is_allowed(
    client: AsyncClient, db: AsyncSession
):
    """F-05: Non-privileged users (member role) must not be blocked by MFA check."""
    import uuid

    from sqlalchemy import select

    from app.core.security import create_access_token, get_password_hash
    from app.models.user import Role, User, UserRole

    result = await db.execute(select(Role).where(Role.name == "member"))
    role = result.scalar_one_or_none()
    if not role:
        role = Role(name="member", description="Regular member", is_system_role=True)
        db.add(role)
        await db.flush()

    user = User(
        email=f"member_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("memberpass123"),
        first_name="Regular",
        last_name="Member",
        is_active=True,
        mfa_enabled=False,
    )
    db.add(user)
    await db.flush()

    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(subject=str(user.id), mfa_authenticated=False)

    response = await client.get(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {token}"},
    )
    # Should not be blocked by MFA (may be 403 for missing permission, not MFA)
    assert response.status_code != 401
    if response.status_code == 403:
        assert (
            "MFA" not in response.text
        ), "FAIL: non-privileged member was blocked by MFA enforcement"
