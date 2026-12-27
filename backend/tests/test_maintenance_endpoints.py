"""
Tests for maintenance endpoints.

This module tests the maintenance API endpoints including:
- Maintenance request management
- Work order tracking
- Vendor management
- Asset management
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.estate import Estate
from app.models.property import Plot


async def _ensure_plot(db: AsyncSession) -> int:
    """Create an estate and plot, return the plot id (FK target for maintenance)."""
    estate = Estate(name="Maintenance Test Estate", code=f"MT-{__import__('uuid').uuid4().hex[:8]}")
    db.add(estate)
    await db.commit()
    await db.refresh(estate)
    plot = Plot(
        plot_number=f"P-{__import__('uuid').uuid4().hex[:8]}",
        category="residential",
        status="occupied",
    )
    db.add(plot)
    await db.commit()
    await db.refresh(plot)
    return plot.id


@pytest.mark.asyncio
async def test_list_maintenance_requests(client: AsyncClient, test_token: str):
    """Test listing maintenance requests."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/maintenance/requests", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_maintenance_request(client: AsyncClient, test_token: str, db: AsyncSession):
    """Test creating a maintenance request."""
    plot_id = await _ensure_plot(db)
    headers = {"Authorization": f"Bearer {test_token}"}
    request_data = {
        "plot_id": plot_id,
        "category": "plumbing",
        "title": "Leaky faucet in kitchen",
        "description": "Need to fix leaking faucet",
    }
    response = await client.post(
        "/api/v1/maintenance/requests",
        json=request_data,
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["category"] == "plumbing"


@pytest.mark.asyncio
async def test_list_work_orders(client: AsyncClient, admin_token: str):
    """Test listing work orders."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.get("/api/v1/maintenance/work-orders", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_work_order(client: AsyncClient, admin_token: str, db: AsyncSession):
    """Test creating a work order."""
    plot_id = await _ensure_plot(db)
    headers = {"Authorization": f"Bearer {admin_token}"}
    order_data = {
        "plot_id": plot_id,
        "title": "Replace water pipe",
        "description": "Replace old water pipe in kitchen",
    }
    response = await client.post(
        "/api/v1/maintenance/work-orders",
        json=order_data,
        headers=headers,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_vendors(client: AsyncClient, admin_token: str):
    """Test listing vendors."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.get("/api/v1/maintenance/vendors", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_vendor(client: AsyncClient, admin_token: str):
    """Test creating a vendor."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    vendor_data = {
        "name": "Plumbing Services Ltd",
        "contact_person": "John Doe",
        "phone": "+254700000000",
        "services": ["plumbing", "drainage"],
    }
    response = await client.post(
        "/api/v1/maintenance/vendors",
        json=vendor_data,
        headers=headers,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_assets(client: AsyncClient, admin_token: str):
    """Test listing assets."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.get("/api/v1/maintenance/assets", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_asset(client: AsyncClient, admin_token: str):
    """Test creating an asset."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    asset_data = {
        "name": "Main Gate Motor",
        "asset_type": "gate",
        "serial_number": "MG-001",
    }
    response = await client.post(
        "/api/v1/maintenance/assets",
        json=asset_data,
        headers=headers,
    )
    assert response.status_code == 200
