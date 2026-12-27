"""
Governance endpoints.

This module provides the governance API endpoints:
- Meeting management
- Meeting attendance
- Resolution management and voting
- Board role management
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    apply_optional_estate_scope,
    assert_same_estate,
    get_current_user,
    require_permissions,
    resolve_write_estate_id,
)
from app.db.session import get_db
from app.models.governance import (
    BoardRole,
    Meeting,
    MeetingAttendee,
    Resolution,
    ResolutionVote,
)
from app.models.user import User
from app.schemas.governance import (
    BoardRoleCreate,
    BoardRoleResponse,
    MeetingAttendeeCreate,
    MeetingAttendeeResponse,
    MeetingCreate,
    MeetingResponse,
    MeetingUpdate,
    ResolutionCreate,
    ResolutionResponse,
    ResolutionVoteCreate,
    ResolutionVoteResponse,
)
from app.services.audit import AuditService

router = APIRouter()


# ============================================================================
# Meeting Endpoints
# ============================================================================


@router.get("/meetings", response_model=list[MeetingResponse])
async def list_meetings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:access")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """List all meetings scoped to caller estate."""
    query = apply_optional_estate_scope(select(Meeting), Meeting, current_user)
    result = await db.execute(query.order_by(Meeting.scheduled_at.desc()).offset(skip).limit(limit))
    meetings = result.scalars().all()
    return meetings


@router.post("/meetings", response_model=MeetingResponse)
async def create_meeting(
    meeting_data: MeetingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """Create a new meeting."""
    payload = meeting_data.model_dump()
    payload["estate_id"] = resolve_write_estate_id(current_user, payload.get("estate_id"))
    meeting = Meeting(**payload)
    db.add(meeting)
    await db.flush()
    await AuditService.log_safe(
        db,
        action="governance.meeting_created",
        user_id=current_user.id,
        resource_type="meeting",
        resource_id=str(meeting.id),
        new_values={"title": getattr(meeting, "title", None)},
        estate_id=meeting.estate_id,
    )
    await db.commit()
    await db.refresh(meeting)
    return meeting


@router.get("/meetings/{meeting_id}", response_model=MeetingResponse)
async def get_meeting(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:access")),
) -> Any:
    """Get a specific meeting."""
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()

    if not meeting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meeting not found",
        )
    assert_same_estate(current_user, getattr(meeting, "estate_id", None))

    return meeting


@router.put("/meetings/{meeting_id}", response_model=MeetingResponse)
async def update_meeting(
    meeting_id: int,
    meeting_data: MeetingUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """Update a meeting."""
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()

    if not meeting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meeting not found",
        )
    assert_same_estate(current_user, getattr(meeting, "estate_id", None))

    for field, value in meeting_data.model_dump(exclude_unset=True).items():
        setattr(meeting, field, value)

    await AuditService.log_safe(
        db,
        action="governance.meeting_updated",
        user_id=current_user.id,
        resource_type="meeting",
        resource_id=str(meeting_id),
        new_values=meeting_data.model_dump(exclude_unset=True),
        estate_id=getattr(meeting, "estate_id", None),
    )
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
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """Add an attendee to a meeting."""
    from uuid import UUID

    meeting = (
        await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    ).scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")
    assert_same_estate(current_user, getattr(meeting, "estate_id", None))

    data = attendee_data.model_dump()
    data.pop("meeting_id", None)
    if isinstance(data.get("member_id"), str):
        data["member_id"] = UUID(data["member_id"])
    attendee = MeetingAttendee(meeting_id=meeting_id, **data)
    db.add(attendee)
    await db.commit()
    await db.refresh(attendee)
    return attendee


@router.get("/meetings/{meeting_id}/attendees", response_model=list[MeetingAttendeeResponse])
async def list_attendees(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:access")),
) -> Any:
    """List attendees for a meeting."""
    meeting = (
        await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    ).scalar_one_or_none()
    if meeting is not None:
        assert_same_estate(current_user, getattr(meeting, "estate_id", None))

    result = await db.execute(
        select(MeetingAttendee).where(MeetingAttendee.meeting_id == meeting_id)
    )
    attendees = result.scalars().all()
    return attendees


# ============================================================================
# Resolution Endpoints
# ============================================================================


@router.get("/resolutions", response_model=list[ResolutionResponse])
async def list_resolutions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:access")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """List resolutions scoped to caller estate."""
    query = apply_optional_estate_scope(select(Resolution), Resolution, current_user)
    result = await db.execute(
        query.order_by(Resolution.created_at.desc()).offset(skip).limit(limit)
    )
    resolutions = result.scalars().all()
    return resolutions


@router.post("/resolutions", response_model=ResolutionResponse)
async def create_resolution(
    resolution_data: ResolutionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """Create a new resolution."""
    from datetime import datetime

    data = resolution_data.model_dump()
    if not data.get("resolution_number"):
        # Generate a temporary resolution number for compatibility
        data["resolution_number"] = f"RES-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    data["estate_id"] = resolve_write_estate_id(current_user, data.get("estate_id"))

    resolution = Resolution(**data)
    db.add(resolution)
    await db.flush()
    await AuditService.log_safe(
        db,
        action="governance.resolution_created",
        user_id=current_user.id,
        resource_type="resolution",
        resource_id=str(resolution.id),
        new_values={"resolution_number": resolution.resolution_number},
        estate_id=resolution.estate_id,
    )
    await db.commit()
    await db.refresh(resolution)
    return resolution


@router.get("/resolutions/{resolution_id}", response_model=ResolutionResponse)
async def get_resolution(
    resolution_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:access")),
) -> Any:
    """Get a specific resolution."""
    result = await db.execute(select(Resolution).where(Resolution.id == resolution_id))
    resolution = result.scalar_one_or_none()

    if not resolution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resolution not found",
        )
    assert_same_estate(current_user, getattr(resolution, "estate_id", None))

    return resolution


@router.post("/resolutions/{resolution_id}/vote", response_model=ResolutionVoteResponse)
async def vote_on_resolution(
    resolution_id: int,
    vote_data: ResolutionVoteCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """Vote on a resolution."""
    from uuid import UUID

    resolution = (
        await db.execute(select(Resolution).where(Resolution.id == resolution_id))
    ).scalar_one_or_none()
    if not resolution:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resolution not found")
    assert_same_estate(current_user, getattr(resolution, "estate_id", None))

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
    await db.flush()
    await AuditService.log_safe(
        db,
        action="governance.resolution_voted",
        user_id=current_user.id,
        resource_type="resolution",
        resource_id=str(resolution_id),
        new_values={"member_id": str(data.get("member_id")), "vote": str(data.get("vote"))},
        estate_id=getattr(resolution, "estate_id", None),
    )
    await db.commit()
    await db.refresh(vote)
    return vote


# ============================================================================
# Board Role Endpoints
# ============================================================================


@router.get("/board-roles", response_model=list[BoardRoleResponse])
async def list_board_roles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:access")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """List board roles scoped to caller estate."""
    query = apply_optional_estate_scope(
        select(BoardRole).where(BoardRole.is_active), BoardRole, current_user
    )
    result = await db.execute(query.offset(skip).limit(limit))
    roles = result.scalars().all()
    return roles


@router.post("/board-roles", response_model=BoardRoleResponse)
async def create_board_role(
    role_data: BoardRoleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list = Depends(require_permissions("governance:manage")),
) -> Any:
    """Create a new board role."""
    from uuid import UUID

    data = role_data.model_dump()
    if isinstance(data.get("member_id"), str):
        data["member_id"] = UUID(data["member_id"])
    data["estate_id"] = resolve_write_estate_id(current_user, data.get("estate_id"))

    role = BoardRole(**data)
    db.add(role)
    await db.flush()
    await AuditService.log_safe(
        db,
        action="governance.board_role_created",
        user_id=current_user.id,
        resource_type="board_role",
        resource_id=str(role.id),
        new_values={"member_id": str(data.get("member_id")), "title": getattr(role, "title", None)},
        estate_id=role.estate_id,
    )
    await db.commit()
    await db.refresh(role)
    return role
