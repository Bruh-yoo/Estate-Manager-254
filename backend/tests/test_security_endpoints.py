"""
Tests for security endpoints and role-based authorization.

This module tests:
- Camera management (CRUD with security/admin/superadmin role)
- Security incident reporting and tracking
- Gate entry/exit management
- Security patrol logging
- Authorization enforcement (401 unauthenticated, 403 insufficient role)

F-02 / F-03 regression tests: POST /security/gate/entry and POST /gate/validate
must require authentication and the security/admin/superadmin role.
Authorization Audit: All security, visitor check-in/out, and gate logs
endpoints must enforce role-based access control.
"""

import pytest
from datetime import datetime, timezone
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash, create_access_token


# ---------------------------------------------------------------------------
# Fixtures for role-based tests
# ---------------------------------------------------------------------------

@pytest.fixture
async def security_user_token(db: AsyncSession) -> str:
    """Create a user with the 'security' role and return a valid JWT for them."""
    from app.models.user import User, Role, UserRole

    result = await db.execute(select(Role).where(Role.name == "security"))
    role = result.scalar_one_or_none()
    if not role:
        role = Role(name="security", description="Security officer", is_system_role=True)
        db.add(role)
        await db.flush()

    email = f"security_{__import__('uuid').uuid4().hex[:8]}@example.com"
    user = User(
        email=email,
        password_hash=get_password_hash("securepass123"),
        first_name="Security",
        last_name="Officer",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(subject=str(user.id), mfa_authenticated=True)
    from tests.conftest import register_mfa_state_for

    await register_mfa_state_for(token)
    return token


@pytest.fixture
async def admin_user_token(db: AsyncSession) -> str:
    """Create a user with the 'admin' role and return a valid JWT for them."""
    from app.models.user import User, Role, UserRole

    result = await db.execute(select(Role).where(Role.name == "admin"))
    role = result.scalar_one_or_none()
    if not role:
        role = Role(name="admin", description="Administrator", is_system_role=True)
        db.add(role)
        await db.flush()

    email = f"admin_{__import__('uuid').uuid4().hex[:8]}@example.com"
    user = User(
        email=email,
        password_hash=get_password_hash("adminpass123"),
        first_name="Admin",
        last_name="User",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(subject=str(user.id), mfa_authenticated=True)
    from tests.conftest import register_mfa_state_for

    await register_mfa_state_for(token)
    return token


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
    assert response.status_code in (200, 201, 404, 422)


# ---------------------------------------------------------------------------
# Authorization Audit: Camera endpoints
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_camera_requires_security_role(client: AsyncClient, test_token: str):
    """POST /security/cameras must reject users without security role."""
    response = await client.post(
        "/api/v1/security/cameras",
        json={"name": "Test", "location": "Loc", "description": "desc"},
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_camera_rejects_unauthenticated(client: AsyncClient):
    """POST /security/cameras must reject unauthenticated requests."""
    response = await client.post(
        "/api/v1/security/cameras",
        json={"name": "Test", "location": "Loc", "description": "desc"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_camera_accepts_security_role(client: AsyncClient, security_user_token: str):
    """POST /security/cameras must accept security role."""
    response = await client.post(
        "/api/v1/security/cameras",
        json={"name": "Test Cam", "location": "Gate", "description": "desc"},
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 201, 422)


@pytest.mark.asyncio
async def test_list_cameras_requires_security_role(client: AsyncClient, test_token: str):
    """GET /security/cameras must reject users without security role."""
    response = await client.get(
        "/api/v1/security/cameras",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_cameras_accepts_security_role(client: AsyncClient, security_user_token: str):
    """GET /security/cameras must accept security role."""
    response = await client.get(
        "/api/v1/security/cameras",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_camera_requires_security_role(client: AsyncClient, test_token: str):
    """GET /security/cameras/{id} must reject users without security role."""
    response = await client.get(
        "/api/v1/security/cameras/9999",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_camera_accepts_security_role(client: AsyncClient, security_user_token: str):
    """GET /security/cameras/{id} must accept security role (404 = auth passed)."""
    response = await client.get(
        "/api/v1/security/cameras/9999",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 404)


@pytest.mark.asyncio
async def test_update_camera_requires_security_role(client: AsyncClient, test_token: str):
    """PUT /security/cameras/{id} must reject users without security role."""
    response = await client.put(
        "/api/v1/security/cameras/9999",
        json={"name": "Updated"},
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_update_camera_accepts_security_role(client: AsyncClient, security_user_token: str):
    """PUT /security/cameras/{id} must accept security role (auth passed = not 401/403)."""
    response = await client.put(
        "/api/v1/security/cameras/9999",
        json={"name": "Updated"},
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 404, 422)


@pytest.mark.asyncio
async def test_update_camera_accepts_admin_role(client: AsyncClient, admin_user_token: str):
    """PUT /security/cameras/{id} must also accept admin role."""
    response = await client.put(
        "/api/v1/security/cameras/9999",
        json={"name": "Updated"},
        headers={"Authorization": f"Bearer {admin_user_token}"},
    )
    assert response.status_code in (200, 404, 422)


# ---------------------------------------------------------------------------
# Authorization Audit: Incident endpoints
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_incidents_requires_security_role(client: AsyncClient, test_token: str):
    """GET /security/incidents must reject users without security role."""
    response = await client.get(
        "/api/v1/security/incidents",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_incidents_accepts_security_role(client: AsyncClient, security_user_token: str):
    """GET /security/incidents must accept security role."""
    response = await client.get(
        "/api/v1/security/incidents",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_incident_requires_security_role(client: AsyncClient, test_token: str):
    """POST /security/incidents must reject users without security role."""
    response = await client.post(
        "/api/v1/security/incidents",
        json={
            "incident_type": "suspicious",
            "severity": "medium",
            "location": "Main Gate",
            "description": "test",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
        },
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_incident_accepts_security_role(client: AsyncClient, security_user_token: str):
    """POST /security/incidents must accept security role."""
    response = await client.post(
        "/api/v1/security/incidents",
        json={
            "incident_type": "suspicious",
            "severity": "medium",
            "location": "Main Gate",
            "description": "test",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
        },
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 201, 422)


@pytest.mark.asyncio
async def test_get_incident_requires_security_role(client: AsyncClient, test_token: str):
    """GET /security/incidents/{id} must reject users without security role."""
    response = await client.get(
        "/api/v1/security/incidents/9999",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_incident_accepts_security_role(client: AsyncClient, security_user_token: str):
    """GET /security/incidents/{id} must accept security role (404 = auth passed)."""
    response = await client.get(
        "/api/v1/security/incidents/9999",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 404)


@pytest.mark.asyncio
async def test_update_incident_requires_security_role(client: AsyncClient, test_token: str):
    """PUT /security/incidents/{id} must reject users without security role."""
    response = await client.put(
        "/api/v1/security/incidents/9999",
        json={"status": "resolved"},
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_update_incident_accepts_security_role(client: AsyncClient, security_user_token: str):
    """PUT /security/incidents/{id} must accept security role (auth passed = not 401/403)."""
    response = await client.put(
        "/api/v1/security/incidents/9999",
        json={"status": "resolved"},
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 404, 422)


# ---------------------------------------------------------------------------
# Authorization Audit: Gate entry listing
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_gate_entries_requires_security_role(client: AsyncClient, test_token: str):
    """GET /security/gate/entries must reject users without security role."""
    response = await client.get(
        "/api/v1/security/gate/entries",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_gate_entries_rejects_unauthenticated(client: AsyncClient):
    """GET /security/gate/entries must reject unauthenticated requests."""
    response = await client.get("/api/v1/security/gate/entries")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_gate_entries_accepts_security_role(client: AsyncClient, security_user_token: str):
    """GET /security/gate/entries must accept security role."""
    response = await client.get(
        "/api/v1/security/gate/entries",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code == 200


# ---------------------------------------------------------------------------
# Authorization Audit: Patrol endpoints
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_patrol_requires_security_role(client: AsyncClient, test_token: str):
    """POST /security/patrol must reject users without security role."""
    response = await client.post(
        "/api/v1/security/patrol",
        json={
            "route_name": "Perimeter Check",
            "start_time": datetime.now(timezone.utc).isoformat(),
            "status": "in_progress",
        },
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_patrol_accepts_security_role(client: AsyncClient, security_user_token: str):
    """POST /security/patrol must accept security role."""
    response = await client.post(
        "/api/v1/security/patrol",
        json={
            "route_name": "Perimeter Check",
            "start_time": datetime.now(timezone.utc).isoformat(),
            "status": "in_progress",
        },
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 201, 422)


@pytest.mark.asyncio
async def test_list_patrols_requires_security_role(client: AsyncClient, test_token: str):
    """GET /security/patrol must reject users without security role."""
    response = await client.get(
        "/api/v1/security/patrol",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_patrols_accepts_security_role(client: AsyncClient, security_user_token: str):
    """GET /security/patrol must accept security role."""
    response = await client.get(
        "/api/v1/security/patrol",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_update_patrol_requires_security_role(client: AsyncClient, test_token: str):
    """PUT /security/patrol/{id} must reject users without security role."""
    response = await client.put(
        "/api/v1/security/patrol/9999",
        json={"status": "completed"},
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_update_patrol_accepts_security_role(client: AsyncClient, security_user_token: str):
    """PUT /security/patrol/{id} must accept security role (auth passed = not 401/403)."""
    response = await client.put(
        "/api/v1/security/patrol/9999",
        json={"status": "completed"},
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 404, 422)


# ---------------------------------------------------------------------------
# Authorization Audit: Visitor check-in/check-out
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_check_in_visitor_requires_security_role(client: AsyncClient, test_token: str):
    """POST /visitor/{id}/check-in must reject users without security role."""
    # Note: URL path depends on app structure, using /api/v1/security/visitor if applicable
    # But following the provided snippets:
    response = await client.post(
        "/api/v1/visitor/999/check-in",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_check_in_visitor_rejects_unauthenticated(client: AsyncClient):
    """POST /visitor/{id}/check-in must reject unauthenticated requests."""
    response = await client.post("/api/v1/visitor/999/check-in")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_check_in_visitor_accepts_security_role(client: AsyncClient, security_user_token: str):
    """POST /visitor/{id}/check-in must accept security role."""
    response = await client.post(
        "/api/v1/visitor/999/check-in",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 404)


@pytest.mark.asyncio
async def test_check_out_visitor_requires_security_role(client: AsyncClient, test_token: str):
    """POST /visitor/{id}/check-out must reject users without security role."""
    response = await client.post(
        "/api/v1/visitor/999/check-out",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_check_out_visitor_rejects_unauthenticated(client: AsyncClient):
    """POST /visitor/{id}/check-out must reject unauthenticated requests."""
    response = await client.post("/api/v1/visitor/999/check-out")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_check_out_visitor_accepts_security_role(client: AsyncClient, security_user_token: str):
    """POST /visitor/{id}/check-out must accept security role."""
    response = await client.post(
        "/api/v1/visitor/999/check-out",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code in (200, 404)


# ---------------------------------------------------------------------------
# Authorization Audit: Gate access logs
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_access_logs_requires_security_role(client: AsyncClient, test_token: str):
    """GET /gate/logs must reject users without security role."""
    response = await client.get(
        "/api/v1/gate/logs",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_access_logs_rejects_unauthenticated(client: AsyncClient):
    """GET /gate/logs must reject unauthenticated requests."""
    response = await client.get("/api/v1/gate/logs")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_access_logs_accepts_security_role(client: AsyncClient, security_user_token: str):
    """GET /gate/logs must accept security role."""
    response = await client.get(
        "/api/v1/gate/logs",
        headers={"Authorization": f"Bearer {security_user_token}"},
    )
    assert response.status_code == 200


# ---------------------------------------------------------------------------
# Original functional tests (updated to use security_user_token)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_camera(client: AsyncClient, security_user_token: str):
    """Test creating a camera as security user."""
    headers = {"Authorization": f"Bearer {security_user_token}"}
    camera_data = {
        "name": "Main Gate Camera",
        "location": "Main Gate",
        "description": "Entry camera at main gate",
        "status": "active",
    }
    response = await client.post(
        "/api/v1/security/cameras",
        json=camera_data,
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Main Gate Camera"


@pytest.mark.asyncio
async def test_get_camera_not_found(client: AsyncClient, security_user_token: str):
    """Test getting non-existent camera as security user."""
    headers = {"Authorization": f"Bearer {security_user_token}"}
    response = await client.get("/api/v1/security/cameras/9999", headers=headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_incidents_func(client: AsyncClient, security_user_token: str):
    """Test listing security incidents as security user."""
    headers = {"Authorization": f"Bearer {security_user_token}"}
    response = await client.get("/api/v1/security/incidents", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_incident_func(client: AsyncClient, security_user_token: str):
    """Test creating a security incident as security user."""
    headers = {"Authorization": f"Bearer {security_user_token}"}
    incident_data = {
        "incident_type": "theft",
        "severity": "medium",
        "location": "Main Gate",
        "description": "Unknown person loitering",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "witness_count": 0,
        "evidence_count": 0,
    }
    response = await client.post(
        "/api/v1/security/incidents",
        json=incident_data,
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["incident_type"] == "theft"


@pytest.mark.asyncio
async def test_list_patrols_func(client: AsyncClient, security_user_token: str):
    """Test listing patrol logs as security user."""
    headers = {"Authorization": f"Bearer {security_user_token}"}
    response = await client.get("/api/v1/security/patrol", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_patrol_func(client: AsyncClient, security_user_token: str):
    """Test creating a patrol log as security user."""
    headers = {"Authorization": f"Bearer {security_user_token}"}
    patrol_data = {
        "route_name": "Perimeter Check",
        "start_time": datetime.now(timezone.utc).isoformat(),
        "checkpoints": {"checkpoint1": "completed"},
        "status": "in_progress",
    }
    response = await client.post(
        "/api/v1/security/patrol",
        json=patrol_data,
        headers=headers,
    )
    assert response.status_code == 200
