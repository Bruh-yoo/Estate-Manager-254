"""
Tests for governance endpoints.

This module tests the governance API endpoints including:
- Meeting management
- Meeting attendance
- Resolution management and voting
- Board role management
"""

from datetime import datetime

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.models.governance import Meeting, Resolution
from app.models.member import Member
from app.models.user import User


async def _make_member(db: AsyncSession) -> Member:
    """Create a real User + Member (FK targets for governance records)."""
    user = User(
        email=f"gov_{__import__('uuid').uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("testpassword123"),
        first_name="Gov",
        last_name="User",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    member = Member(
        id=user.id, member_number=f"MB-{__import__('uuid').uuid4().hex[:6]}", status="active"
    )
    db.add(member)
    await db.commit()
    await db.refresh(member)
    return member


@pytest.mark.asyncio
async def test_list_meetings(client: AsyncClient, admin_token: str):
    """Test listing meetings."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.get("/api/v1/governance/meetings", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_meeting(client: AsyncClient, admin_token: str):
    """Test creating a meeting."""
    headers = {"Authorization": f"Bearer {admin_token}"}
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
async def test_list_meeting_attendees(client: AsyncClient, admin_token: str):
    """Test listing meeting attendees."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.get("/api/v1/governance/meetings/1/attendees", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_add_attendee(client: AsyncClient, admin_token: str, db: AsyncSession):
    """Test adding an attendee to a meeting."""
    # Create prerequisite meeting and member
    meeting = Meeting(title="Attendee Test", meeting_type="board", scheduled_at=datetime.utcnow())
    db.add(meeting)
    await db.commit()
    await db.refresh(meeting)
    member = await _make_member(db)

    headers = {"Authorization": f"Bearer {admin_token}"}
    attendee_data = {
        "meeting_id": meeting.id,
        "member_id": str(member.id),
    }
    response = await client.post(
        f"/api/v1/governance/meetings/{meeting.id}/attendees",
        json=attendee_data,
        headers=headers,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_resolutions(client: AsyncClient, admin_token: str):
    """Test listing resolutions."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.get("/api/v1/governance/resolutions", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_resolution(client: AsyncClient, admin_token: str, db: AsyncSession):
    """Test creating a resolution."""
    # Create prerequisite meeting
    meeting = Meeting(title="Resolution Test", meeting_type="board", scheduled_at=datetime.utcnow())
    db.add(meeting)
    await db.commit()
    await db.refresh(meeting)

    headers = {"Authorization": f"Bearer {admin_token}"}
    resolution_data = {
        "meeting_id": meeting.id,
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
async def test_vote_on_resolution(client: AsyncClient, admin_token: str, db: AsyncSession):
    """Test voting on a resolution."""
    # Create prerequisite meeting and resolution
    meeting = Meeting(title="Vote Test", meeting_type="board", scheduled_at=datetime.utcnow())
    db.add(meeting)
    await db.commit()
    await db.refresh(meeting)
    resolution = Resolution(
        meeting_id=meeting.id, title="Test Resolution", description="Testing voting"
    )
    db.add(resolution)
    await db.commit()
    await db.refresh(resolution)
    member = await _make_member(db)

    headers = {"Authorization": f"Bearer {admin_token}"}
    vote_data = {
        "resolution_id": resolution.id,
        "member_id": str(member.id),
        "vote": "for",
    }
    response = await client.post(
        f"/api/v1/governance/resolutions/{resolution.id}/vote",
        json=vote_data,
        headers=headers,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_board_roles(client: AsyncClient, admin_token: str):
    """Test listing board roles."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.get("/api/v1/governance/board-roles", headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_board_role(client: AsyncClient, admin_token: str, db: AsyncSession):
    """Test creating a board role."""
    member = await _make_member(db)

    headers = {"Authorization": f"Bearer {admin_token}"}
    role_data = {
        "member_id": str(member.id),
        "role_name": "secretary",
        "start_date": "2024-01-01",
    }
    response = await client.post(
        "/api/v1/governance/board-roles",
        json=role_data,
        headers=headers,
    )
    assert response.status_code == 200
