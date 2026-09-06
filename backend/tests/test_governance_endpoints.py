"""
Tests for governance endpoints.

This module tests the governance API endpoints including:
- Meeting management
- Meeting attendance
- Resolution management and voting
- Board role management
"""

import pytest
from datetime import datetime
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_meetings(client: AsyncClient, test_token: str):
    """Test listing meetings."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/governance/meetings", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_meeting(client: AsyncClient, test_token: str):
    """Test creating a meeting."""
    headers = {"Authorization": f"Bearer {test_token}"}
    meeting_data = {
        "title": "Monthly Board Meeting",
        "meeting_type": "board",
        "scheduled_at": datetime.utcnow().isoformat(),
        "location": "Conference Room",
        "agenda": "Review budget and maintenance updates",
    }
    response = await client.post(
        "/api/v1/governance/meetings",
        json=meeting_data,
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Monthly Board Meeting"


@pytest.mark.asyncio
async def test_list_meeting_attendees(client: AsyncClient, test_token: str):
    """Test listing meeting attendees."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/governance/meetings/1/attendees", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_add_attendee(client: AsyncClient, test_token: str):
    """Test adding an attendee to a meeting."""
    headers = {"Authorization": f"Bearer {test_token}"}
    attendee_data = {
        "meeting_id": 1,
        "member_id": "00000000-0000-0000-0000-000000000001",
    }
    response = await client.post(
        "/api/v1/governance/meetings/1/attendees",
        json=attendee_data,
        headers=headers,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_resolutions(client: AsyncClient, test_token: str):
    """Test listing resolutions."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/governance/resolutions", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_resolution(client: AsyncClient, test_token: str):
    """Test creating a resolution."""
    headers = {"Authorization": f"Bearer {test_token}"}
    resolution_data = {
        "meeting_id": 1,
        "title": "Approve Q3 Budget",
        "description": "Motion to approve the Q3 operational budget",
    }
    response = await client.post(
        "/api/v1/governance/resolutions",
        json=resolution_data,
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Approve Q3 Budget"


@pytest.mark.asyncio
async def test_vote_on_resolution(client: AsyncClient, test_token: str):
    """Test voting on a resolution."""
    headers = {"Authorization": f"Bearer {test_token}"}
    vote_data = {
        "resolution_id": 1,
        "member_id": "00000000-0000-0000-0000-000000000001",
        "vote": "for",
    }
    response = await client.post(
        "/api/v1/governance/resolutions/1/vote",
        json=vote_data,
        headers=headers,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_board_roles(client: AsyncClient, test_token: str):
    """Test listing board roles."""
    headers = {"Authorization": f"Bearer {test_token}"}
    response = await client.get("/api/v1/governance/board-roles", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_board_role(client: AsyncClient, test_token: str):
    """Test creating a board role."""
    headers = {"Authorization": f"Bearer {test_token}"}
    role_data = {
        "member_id": "00000000-0000-0000-0000-000000000001",
        "role_name": "secretary",
        "start_date": "2024-01-01",
    }
    response = await client.post(
        "/api/v1/governance/board-roles",
        json=role_data,
        headers=headers,
    )
    assert response.status_code == 200
