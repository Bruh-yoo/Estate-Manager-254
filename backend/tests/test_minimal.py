"""Minimal runtime smoke tests (runnable on SQLite)."""

import uuid
from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, get_password_hash
from app.models.user import Role, User, UserRole


async def _create_role_user(db: AsyncSession, role_name: str) -> User:
    """Create a user assigned the given role and return the User row."""
    result = await db.execute(select(Role).where(Role.name == role_name))
    role = result.scalar_one_or_none()
    if role is None:
        role = Role(name=role_name, description=role_name.title(), is_system_role=True)
        db.add(role)
        await db.flush()

    email = f"{role_name}_{uuid.uuid4().hex[:8]}@example.com"
    user = User(
        email=email,
        password_hash=get_password_hash("testpassword123"),
        first_name="Test",
        last_name=role_name.title(),
        is_active=True,
    )
    db.add(user)
    await db.flush()

    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)
    return user


@pytest.mark.asyncio
async def test_create_incident_minimal(client: AsyncClient, db: AsyncSession):
    """POST /security/incidents works for an MFA-authenticated security officer.

    The endpoint enforces role-based access control (security/admin/superadmin)
    against the database and requires MFA for privileged roles, so this test
    drives a real DB-backed security user with an mfa_auth token.
    """
    user = await _create_role_user(db, "security")
    token = create_access_token(subject=str(user.id), mfa_authenticated=True)
    from tests.conftest import register_mfa_state_for

    await register_mfa_state_for(token)
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "incident_type": "theft",
        "severity": "medium",
        "location": "Main Gate",
        "description": "Test",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "witness_count": 0,
        "evidence_count": 0,
    }
    response = await client.post("/api/v1/security/incidents", json=data, headers=headers)
    assert response.status_code == 200
