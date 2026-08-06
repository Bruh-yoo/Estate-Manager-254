"""
Tests for security endpoints.

This module tests the security API endpoints including:
- Camera management
- Security incidents
- Gate entry/exit
- Patrol logs

F-02 / F-03 regression tests: POST /security/gate/entry and POST /gate/validate
must require authentication and the security/admin/superadmin role.
"""

import pytest
from datetime import datetime
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


# ---------------------------------------------------------------------------
# Fixtures for role-based tests (F-02 / F-03)
# ---------------------------------------------------------------------------

@pytest.fixture
async def security_user_token(db: AsyncSession) -> str:
    """Create a user with the 'security' role and return a valid JWT for them."""
    from app.models.user import User, Role, UserRole
    from app.core.security import get_password_hash, create_access_token
    import uuid

    # Create the security role if it doesn't exist
    from sqlalchemy import select
    result = await db.execute(select(Role).where(Role.name == "security"))
    role = result.scalar_one_or_none()
    if not role:
        role = Role(name="security", description="Security officer", is_system_role=True)
        db.add(role)
        await db.flush()

    # Create a user
    user = User(
        email=f"security_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("securepass123"),
        first_name="Security",
        last_name="Officer",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    # Assign the security role
    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)

    return create_access_token(subject=str(user.id), mfa_authenticated=True)


# ---------------------------------------------------------------------------
# F-02: POST /security/gate/entry — must require auth + security role
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_gate_entry_rejects_unauthenticated(client: AsyncClient):
    """F-02: Anonymous POST to /security/gate/entry must return 401."""
    response = await client.post(
        "/api/v1/security/gate/entry",
        json={"vehicle_plate": "KCA 123A", "entry_type": "vehicle"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_gate_entry_rejects_insufficient_role(client: AsyncClient, test_token: str):
    """F-02: Authenticated user without security role must get 403."""
    response = await client.post(
        "/api/v1/security/gate/entry",
        json={"vehicle_plate": "KCA 123A", "entry_type": "vehicle"},
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_gate_entry_accepts_security_role(client: AsyncClient, security_user_token: str):
    """F-02: User with security role must be able to POST to /security/gate/entry."""
    response = await client.post(
        "/api/v1/security/gate/entry",
        json={"vehicle_plate": "KCA 123A", "entry_type": "vehicle"},
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    # 200 or 201 means auth passed; 422 means auth passed but schema mismatch
    # (acceptable — we're testing auth, not the full business logic here)
    assert response.status_code in (200, 201, 422)


# ---------------------------------------------------------------------------
# F-03: POST /gate/validate — must require auth + security role
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_gate_validate_rejects_unauthenticated(client: AsyncClient):
    """F-03: Anonymous POST to /gate/validate must return 401."""
    response = await client.post(
        "/api/v1/gate/validate",
        json={"access_id": 1},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_gate_validate_rejects_insufficient_role(client: AsyncClient, test_token: str):
    """F-03: Authenticated user without security role must get 403."""
    response = await client.post(
        "/api/v1/gate/validate",
        json={"access_id": 1},
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_gate_validate_accepts_security_role(client: AsyncClient, security_user_token: str):
    """F-03: User with security role must pass auth on /gate/validate."""
    response = await client.post(
        "/api/v1/gate/validate",
        json={"access_id": 99999},
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    # 404 means auth passed, record not found — that's the expected outcome
    # 422 means auth passed, schema issue
    assert response.status_code in (200, 201, 404, 422)


# ---------------------------------------------------------------------------
# Original tests (unchanged)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_cameras(client: AsyncClient, test_token: str):
    """Test listing all cameras."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/security/cameras", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_camera(client: AsyncClient, test_token: str):
    """Test creating a camera."""
    headers = {"Authorization": f"Bearer {test_token}"}
    camera_data = {
        "name": "Main Gate Camera",
        "location": "Main Gate",
        "description": "Entry camera at main gate",
    }
    response = await client.post(
        "/api/v1/security/cameras",
        json=camera_data,
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Main Gate Camera"


@pytest.mark.asyncio
async def test_get_camera_not_found(client: AsyncClient, test_token: str):
    """Test getting non-existent camera."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/security/cameras/9999", headers=headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_incidents(client: AsyncClient, test_token: str):
    """Test listing security incidents."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/security/incidents", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_incident(client: AsyncClient, test_token: str):
    """Test creating a security incident."""
    headers = {"Authorization": f"Bearer {test_token}"}
    incident_data = {
        "incident_type": "suspicious",
        "severity": "medium",
        "description": "Unknown person loitering",
        "incident_time": datetime.utcnow().isoformat(),
    }
    response = await client.post(
        "/api/v1/security/incidents",
        json=incident_data,
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["incident_type"] == "suspicious"


@pytest.mark.asyncio
async def test_list_patrols(client: AsyncClient, test_token: str):
    """Test listing patrol logs."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/security/patrol", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_patrol(client: AsyncClient, test_token: str):
    """Test creating a patrol log."""
    headers = {"Authorization": f"Bearer {test_token}"}
    patrol_data = {
        "route_name": "Perimeter Check",
        "start_time": datetime.utcnow().isoformat(),
        "checkpoints": {"checkpoint1": "completed"},
    }
    response = await client.post(
        "/api/v1/security/patrol",
        json=patrol_data,
        headers=headers,
    )
    assert response.status_code == 200