"""RBAC authorization tests."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
import uuid
from app.models.user import User
from app.core.security import get_password_hash


@pytest.mark.asyncio
async def test_access_without_token(client: AsyncClient):
    """Test that endpoints require authentication."""
    response = await client.get("/api/v1/members")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_access_with_invalid_token(client: AsyncClient):
    """Test that invalid tokens are rejected."""
    response = await client.get(
        "/api/v1/members",
        headers={"Authorization": "Bearer invalid_token"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_access_with_valid_token_no_permissions(client: AsyncClient, test_token: str):
    """Test that valid token without permissions gets 403."""
    response = await client.get(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_access_with_permissions(client: AsyncClient, test_token_with_permissions: str):
    """Test that valid token with permissions gets 200."""
    response = await client.get(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {test_token_with_permissions}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_permission_check_for_different_endpoints(client: AsyncClient, db: AsyncSession):
    """Test that different endpoints require different permissions."""
    # Create a real DB user whose token only carries members:read.
    user = User(
        email=f"permcheck_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("testpassword123"),
        first_name="PermCheck",
        last_name="User",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(
        subject=str(user.id),
        permissions=["members:read"],
    )
    headers = {"Authorization": f"Bearer {token}"}

    # Should fail for properties endpoint
    response = await client.get("/api/v1/properties", headers=headers)
    assert response.status_code == 403

    # Should fail for contributions endpoint
    response = await client.get("/api/v1/contributions", headers=headers)
    assert response.status_code == 403

    # Should fail for payments endpoint
    response = await client.get("/api/v1/payments", headers=headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_properties_endpoint_requires_auth(client: AsyncClient):
    """Test that properties endpoint requires authentication."""
    response = await client.get("/api/v1/properties")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_properties_endpoint_requires_permission(client: AsyncClient, test_token: str):
    """Test that properties endpoint requires properties:read permission."""
    response = await client.get(
        "/api/v1/properties",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_properties_endpoint_with_permission(client: AsyncClient, test_token_with_permissions: str):
    """Test that properties endpoint works with correct permission."""
    response = await client.get(
        "/api/v1/properties",
        headers={"Authorization": f"Bearer {test_token_with_permissions}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_contributions_endpoint_requires_auth(client: AsyncClient):
    """Test that contributions endpoint requires authentication."""
    response = await client.get("/api/v1/contributions")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_contributions_endpoint_requires_permission(client: AsyncClient, test_token: str):
    """Test that contributions endpoint requires contributions:read permission."""
    response = await client.get(
        "/api/v1/contributions",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_contributions_endpoint_with_permission(client: AsyncClient, test_token_with_permissions: str):
    """Test that contributions endpoint works with correct permission."""
    response = await client.get(
        "/api/v1/contributions",
        headers={"Authorization": f"Bearer {test_token_with_permissions}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_payments_endpoint_requires_auth(client: AsyncClient):
    """Test that payments endpoint requires authentication."""
    response = await client.get("/api/v1/payments")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_payments_endpoint_requires_permission(client: AsyncClient, test_token: str):
    """Test that payments endpoint requires payments:read permission."""
    response = await client.get(
        "/api/v1/payments",
        headers={"Authorization": f"Bearer {test_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_payments_endpoint_with_permission(client: AsyncClient, test_token_with_permissions: str):
    """Test that payments endpoint works with correct permission."""
    response = await client.get(
        "/api/v1/payments",
        headers={"Authorization": f"Bearer {test_token_with_permissions}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_member_requires_manage_permission(client: AsyncClient, test_token: str):
    """Test that create member endpoint requires members:manage permission."""
    response = await client.post(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {test_token}"},
        json={
            "id": "00000000-0000-0000-0000-000000000000",
            "member_number": "M001",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_property_requires_manage_permission(client: AsyncClient, test_token: str):
    """Test that create property endpoint requires properties:manage permission."""
    response = await client.post(
        "/api/v1/properties",
        headers={"Authorization": f"Bearer {test_token}"},
        json={
            "plot_number": "P001",
            "block": "A",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_contribution_requires_manage_permission(client: AsyncClient, test_token: str):
    """Test that create contribution endpoint requires contributions:manage permission."""
    response = await client.post(
        "/api/v1/contributions",
        headers={"Authorization": f"Bearer {test_token}"},
        json={
            "member_id": "00000000-0000-0000-0000-000000000000",
            "amount_due": 5000.00,
            "due_date": "2024-12-31",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_payment_requires_manage_permission(client: AsyncClient, test_token: str):
    """Test that create payment endpoint requires payments:manage permission."""
    response = await client.post(
        "/api/v1/payments",
        headers={"Authorization": f"Bearer {test_token}"},
        json={
            "member_id": "00000000-0000-0000-0000-000000000000",
            "amount": 1000.00,
            "payment_date": "2024-01-01",
            "payment_method": "cash",
        },
    )
    assert response.status_code == 403