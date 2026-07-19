"""
Tests for security endpoints.

This module tests the security API endpoints including:
- Camera management
- Security incidents
- Gate entry/exit
- Patrol logs
"""

import pytest
from datetime import datetime
from httpx import AsyncClient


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