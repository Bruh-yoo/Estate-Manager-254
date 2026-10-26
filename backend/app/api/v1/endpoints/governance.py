"""
Governance endpoints.

This module provides the governance API endpoints:
- Meeting management
- Meeting attendance
- Resolution management and voting
- Board role management
"""

from typing import Any, List

from fastapi import Query, APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.governance import (
    Meeting,
    MeetingAttendee,
    Resolution,
    ResolutionVote,
    BoardRole,
)
from app.schemas.governance import (
    MeetingCreate,
    MeetingUpdate,
    MeetingResponse,
    MeetingAttendeeCreate,
    MeetingAttendeeResponse,
    ResolutionCreate,
    ResolutionResponse,
    ResolutionVoteCreate,
    ResolutionVoteResponse,
    BoardRoleCreate,
    BoardRoleResponse,
)

router = APIRouter()


# ============================================================================
# Meeting Endpoints
# ============================================================================

@router.get("/meetings", response_model=List[MeetingResponse])
async def list_meetings(
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:access")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """
    List all meetings.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List of MeetingResponse objects
    """
    result = await db.execute(
        select(Meeting)
        .order_by(Meeting.scheduled_at.desc())
        .offset(skip)
        .limit(limit)
    )
    meetings = result.scalars().all()
    return meetings


@router.post("/meetings", response_model=MeetingResponse)
async def create_meeting(
    meeting_data: MeetingCreate,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """
    Create a new meeting.

    Args:
        meeting_data: Meeting creation data
        db: Database session

    Returns:
        Created MeetingResponse
    """
    meeting = Meeting(**meeting_data.model_dump())
    db.add(meeting)
    await db.commit()
    await db.refresh(meeting)
    return meeting


@router.get("/meetings/{meeting_id}", response_model=MeetingResponse)
async def get_meeting(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:access")),
) -> Any:
    """
    Get a specific meeting.

    Args:
        meeting_id: Meeting ID
        db: Database session

    Returns:
        MeetingResponse
    """
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()

    if not meeting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meeting not found",
        )

    return meeting


@router.put("/meetings/{meeting_id}", response_model=MeetingResponse)
async def update_meeting(
    meeting_id: int,
    meeting_data: MeetingUpdate,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """
    Update a meeting.

    Args:
        meeting_id: Meeting ID
        meeting_data: Update data
        db: Database session

    Returns:
        Updated MeetingResponse
    """
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()

    if not meeting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meeting not found",
        )

    for field, value in meeting_data.model_dump(exclude_unset=True).items():
        setattr(meeting, field, value)

    await db.commit()
    await db.refresh(meeting)
    return meeting


# ============================================================================
# Meeting Attendee Endpoints
# ============================================================================

@router.post("/meetings/{meeting_id}/attendees", response_model=MeetingAttendeeResponse)
async def add_attendee(
    meeting_id: int,
    attendee_data: MeetingAttendeeCreate,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """
    Add an attendee to a meeting.

    Args:
        meeting_id: Meeting ID
        attendee_data: Attendee creation data
        db: Database session

    Returns:
        Created MeetingAttendeeResponse
    """
    from uuid import UUID
    data = attendee_data.model_dump()
    data.pop("meeting_id", None)
    if isinstance(data.get("member_id"), str):
        data["member_id"] = UUID(data["member_id"])
    attendee = MeetingAttendee(meeting_id=meeting_id, **data)
    db.add(attendee)
    await db.commit()
    await db.refresh(attendee)
    return attendee


@router.get("/meetings/{meeting_id}/attendees", response_model=List[MeetingAttendeeResponse])
async def list_attendees(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:access")),
) -> Any:
    """
    List attendees for a meeting.

    Args:
        meeting_id: Meeting ID
        db: Database session

    Returns:
        List of MeetingAttendeeResponse objects
    """
    result = await db.execute(
        select(MeetingAttendee).where(MeetingAttendee.meeting_id == meeting_id)
    )
    attendees = result.scalars().all()
    return attendees


# ============================================================================
# Resolution Endpoints
# ============================================================================

@router.get("/resolutions", response_model=List[ResolutionResponse])
async def list_resolutions(
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:access")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """
    List all resolutions.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List of ResolutionResponse objects
    """
    result = await db.execute(
        select(Resolution)
        .order_by(Resolution.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    resolutions = result.scalars().all()
    return resolutions


@router.post("/resolutions", response_model=ResolutionResponse)
async def create_resolution(
    resolution_data: ResolutionCreate,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """
    Create a new resolution.

    Args:
        resolution_data: Resolution creation data
        db: Database session

    Returns:
        Created ResolutionResponse
    """
    from datetime import datetime
    data = resolution_data.model_dump()
    if not data.get("resolution_number"):
        # Generate a temporary resolution number for compatibility
        data["resolution_number"] = f"RES-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    resolution = Resolution(**data)
    db.add(resolution)
    await db.commit()
    await db.refresh(resolution)
    return resolution


@router.get("/resolutions/{resolution_id}", response_model=ResolutionResponse)
async def get_resolution(
    resolution_id: int,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:access")),
) -> Any:
    """
    Get a specific resolution.

    Args:
        resolution_id: Resolution ID
        db: Database session

    Returns:
        ResolutionResponse
    """
    result = await db.execute(select(Resolution).where(Resolution.id == resolution_id))
    resolution = result.scalar_one_or_none()

    if not resolution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resolution not found",
        )

    return resolution


@router.post("/resolutions/{resolution_id}/vote", response_model=ResolutionVoteResponse)
async def vote_on_resolution(
    resolution_id: int,
    vote_data: ResolutionVoteCreate,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """
    Vote on a resolution.

    Args:
        resolution_id: Resolution ID
        vote_data: Vote data
        db: Database session

    Returns:
        Created ResolutionVoteResponse
    """
    from uuid import UUID
    data = vote_data.model_dump()
    if isinstance(data.get("member_id"), str):
        data["member_id"] = UUID(data["member_id"])

    result = await db.execute(
        select(ResolutionVote).where(
            ResolutionVote.resolution_id == resolution_id,
            ResolutionVote.member_id == data["member_id"],
        )
    )
    existing_vote = result.scalar_one_or_none()

    if existing_vote:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Member has already voted on this resolution",
        )

    data.pop("resolution_id", None)
    vote = ResolutionVote(resolution_id=resolution_id, **data)
    db.add(vote)
    await db.commit()
    await db.refresh(vote)
    return vote


# ============================================================================
# Board Role Endpoints
# ============================================================================

@router.get("/board-roles", response_model=List[BoardRoleResponse])
async def list_board_roles(
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:access")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """
    List all board roles.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List of BoardRoleResponse objects
    """
    result = await db.execute(
        select(BoardRole)
        .where(BoardRole.is_active)
        .offset(skip)
        .limit(limit)
    )
    roles = result.scalars().all()
    return roles


@router.post("/board-roles", response_model=BoardRoleResponse)
async def create_board_role(
    role_data: BoardRoleCreate,
    db: AsyncSession = Depends(get_db),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """
    Create a new board role.

    Args:
        role_data: Board role creation data
        db: Database session

    Returns:
        Created BoardRoleResponse
    """
    from uuid import UUID
    data = role_data.model_dump()
    if isinstance(data.get("member_id"), str):
        data["member_id"] = UUID(data["member_id"])

    role = BoardRole(**data)
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return role
