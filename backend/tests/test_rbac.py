"""RBAC authorization tests."""

import pytest
from httpx import AsyncClient

from app.core.security import create_access_token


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
async def test_permission_check_for_different_endpoints(client: AsyncClient):
    """Test that different endpoints require different permissions."""
    # Token with members permissions
    token = create_access_token(
        subject="test-user-id",
        permissions=["members:read"],
    )
    
    # Should fail for properties endpoint
    response = await client.get(
        "/api/v1/properties",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    
    # Should fail for contributions endpoint
    response = await client.get(
        "/api/v1/contributions",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    
    # Should fail for payments endpoint
    response = await client.get(
        "/api/v1/payments",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403