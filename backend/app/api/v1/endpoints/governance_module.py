"""
Governance API endpoints - Meetings, resolutions, voting, minutes.

Routes:
  POST   /api/v1/governance/meetings              Create meeting
  GET    /api/v1/governance/meetings              List meetings
  GET    /api/v1/governance/meetings/{id}         Get meeting
  PUT    /api/v1/governance/meetings/{id}         Update meeting
  
  POST   /api/v1/governance/resolutions           Create resolution
  GET    /api/v1/governance/resolutions           List resolutions
  GET    /api/v1/governance/resolutions/{id}      Get resolution
  PUT    /api/v1/governance/resolutions/{id}      Update resolution
  POST   /api/v1/governance/resolutions/{id}/conclude-voting
  
  POST   /api/v1/governance/votes                 Cast vote
  GET    /api/v1/governance/votes                 List votes
  
  POST   /api/v1/governance/minutes               Create minutes
  GET    /api/v1/governance/minutes               List minutes
  GET    /api/v1/governance/minutes/{id}          Get minutes
  PUT    /api/v1/governance/minutes/{id}          Update minutes
  POST   /api/v1/governance/minutes/{id}/approve  Approve minutes
  
  GET    /api/v1/governance/summary               Summary stats
  GET    /api/v1/governance/dashboard             Dashboard
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_current_user
from app.core.security import verify_permission
from app.models.user import User
from app.schemas.governance import (
    GovernanceMeetingCreate,
    GovernanceMeetingUpdate,
    GovernanceMeetingResponse,
    GovernanceResolutionCreate,
    GovernanceResolutionUpdate,
    GovernanceResolutionResponse,
    GovernanceVoteCreate,
    GovernanceVoteResponse,
    GovernanceMinutesCreate,
    GovernanceMinutesUpdate,
    GovernanceMinutesResponse,
    GovernanceMeetingSummary,
    GovernanceResolutionSummary,
    GovernanceDashboard,
)
from app.services.governance import GovernanceService

router = APIRouter(prefix="/api/v1/governance", tags=["governance"])


# ==================== MEETINGS ====================

@router.post("/meetings", response_model=GovernanceMeetingResponse, status_code=status.HTTP_201_CREATED)
async def create_meeting(
    data: GovernanceMeetingCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceMeetingResponse:
    """Create governance meeting."""
    await verify_permission(current_user, "governance:write", db)
    
    service = GovernanceService(db)
    meeting = await service.create_meeting(data, current_user.id)
    await db.commit()
    return meeting


@router.get("/meetings", response_model=dict)
async def list_meetings(
    meeting_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    future_only: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List meetings."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    meetings, total = await service.list_meetings(
        meeting_type=meeting_type,
        status=status,
        future_only=future_only,
        skip=skip,
        limit=limit,
    )
    return {
        "items": meetings,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/meetings/{meeting_id}", response_model=GovernanceMeetingResponse)
async def get_meeting(
    meeting_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceMeetingResponse:
    """Get meeting details."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    meeting = await service.get_meeting(meeting_id)
    
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    return meeting


@router.put("/meetings/{meeting_id}", response_model=GovernanceMeetingResponse)
async def update_meeting(
    meeting_id: int,
    data: GovernanceMeetingUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceMeetingResponse:
    """Update meeting."""
    await verify_permission(current_user, "governance:write", db)
    
    service = GovernanceService(db)
    meeting = await service.update_meeting(meeting_id, data)
    
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    await db.commit()
    return meeting


# ==================== RESOLUTIONS ====================

@router.post("/resolutions", response_model=GovernanceResolutionResponse, status_code=status.HTTP_201_CREATED)
async def create_resolution(
    data: GovernanceResolutionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceResolutionResponse:
    """Create resolution."""
    await verify_permission(current_user, "governance:write", db)
    
    service = GovernanceService(db)
    resolution = await service.create_resolution(data, current_user.id)
    await db.commit()
    return resolution


@router.get("/resolutions", response_model=dict)
async def list_resolutions(
    meeting_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List resolutions."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    resolutions, total = await service.list_resolutions(
        meeting_id=meeting_id,
        status=status,
        skip=skip,
        limit=limit,
    )
    return {
        "items": resolutions,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/resolutions/{resolution_id}", response_model=GovernanceResolutionResponse)
async def get_resolution(
    resolution_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceResolutionResponse:
    """Get resolution details."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    resolution = await service.get_resolution(resolution_id)
    
    if not resolution:
        raise HTTPException(status_code=404, detail="Resolution not found")
    
    return resolution


@router.put("/resolutions/{resolution_id}", response_model=GovernanceResolutionResponse)
async def update_resolution(
    resolution_id: int,
    data: GovernanceResolutionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceResolutionResponse:
    """Update resolution."""
    await verify_permission(current_user, "governance:write", db)
    
    service = GovernanceService(db)
    resolution = await service.update_resolution(resolution_id, data)
    
    if not resolution:
        raise HTTPException(status_code=404, detail="Resolution not found")
    
    await db.commit()
    return resolution


@router.post("/resolutions/{resolution_id}/conclude-voting", response_model=GovernanceResolutionResponse)
async def conclude_voting(
    resolution_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceResolutionResponse:
    """Conclude voting on resolution."""
    await verify_permission(current_user, "governance:write", db)
    
    service = GovernanceService(db)
    resolution = await service.conclude_voting(resolution_id)
    
    if not resolution:
        raise HTTPException(status_code=404, detail="Resolution not found")
    
    await db.commit()
    return resolution


# ==================== VOTES ====================

@router.post("/votes", response_model=GovernanceVoteResponse, status_code=status.HTTP_201_CREATED)
async def cast_vote(
    data: GovernanceVoteCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceVoteResponse:
    """Cast vote on resolution."""
    await verify_permission(current_user, "governance:vote", db)
    
    service = GovernanceService(db)
    vote = await service.cast_vote(data, current_user.id)
    await db.commit()
    return vote


@router.get("/votes", response_model=dict)
async def list_votes(
    resolution_id: int = Query(...),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List votes for resolution."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    votes, total = await service.list_votes(
        resolution_id=resolution_id,
        skip=skip,
        limit=limit,
    )
    return {
        "items": votes,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


# ==================== MINUTES ====================

@router.post("/minutes", response_model=GovernanceMinutesResponse, status_code=status.HTTP_201_CREATED)
async def create_minutes(
    data: GovernanceMinutesCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceMinutesResponse:
    """Create meeting minutes."""
    await verify_permission(current_user, "governance:write", db)
    
    service = GovernanceService(db)
    minutes = await service.create_minutes(data, current_user.id)
    await db.commit()
    return minutes


@router.get("/minutes", response_model=dict)
async def list_minutes(
    meeting_id: Optional[int] = Query(None),
    approved_only: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List minutes."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    minutes_list, total = await service.list_minutes(
        meeting_id=meeting_id,
        approved_only=approved_only,
        skip=skip,
        limit=limit,
    )
    return {
        "items": minutes_list,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/minutes/{minutes_id}", response_model=GovernanceMinutesResponse)
async def get_minutes(
    minutes_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceMinutesResponse:
    """Get minutes details."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    minutes = await service.get_minutes(minutes_id)
    
    if not minutes:
        raise HTTPException(status_code=404, detail="Minutes not found")
    
    return minutes


@router.put("/minutes/{minutes_id}", response_model=GovernanceMinutesResponse)
async def update_minutes(
    minutes_id: int,
    data: GovernanceMinutesUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceMinutesResponse:
    """Update minutes."""
    await verify_permission(current_user, "governance:write", db)
    
    service = GovernanceService(db)
    minutes = await service.update_minutes(minutes_id, data)
    
    if not minutes:
        raise HTTPException(status_code=404, detail="Minutes not found")
    
    await db.commit()
    return minutes


@router.post("/minutes/{minutes_id}/approve", response_model=GovernanceMinutesResponse)
async def approve_minutes(
    minutes_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceMinutesResponse:
    """Approve minutes."""
    await verify_permission(current_user, "governance:write", db)
    
    service = GovernanceService(db)
    minutes = await service.approve_minutes(minutes_id, current_user.id)
    
    if not minutes:
        raise HTTPException(status_code=404, detail="Minutes not found")
    
    await db.commit()
    return minutes


# ==================== REPORTING ====================

@router.get("/summary", response_model=dict)
async def get_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get governance summary."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    
    meeting_summary = await service.get_meeting_summary()
    resolution_summary = await service.get_resolution_summary()
    unapproved_minutes = await service.get_unapproved_minutes_count()
    
    return {
        "meetings": meeting_summary,
        "resolutions": resolution_summary,
        "unapproved_minutes": unapproved_minutes,
    }


@router.get("/dashboard", response_model=GovernanceDashboard)
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GovernanceDashboard:
    """Get governance dashboard."""
    await verify_permission(current_user, "governance:read", db)
    
    service = GovernanceService(db)
    
    # Get upcoming meetings
    upcoming_meetings, _ = await service.list_meetings(
        future_only=True, limit=5
    )
    
    # Get recent resolutions
    recent_resolutions, _ = await service.list_resolutions(limit=10)
    
    # Get summary stats
    meeting_summary = await service.get_meeting_summary()
    resolution_summary = await service.get_resolution_summary()
    unapproved_minutes = await service.get_unapproved_minutes_count()
    
    meeting_summary_obj = GovernanceMeetingSummary(
        total_meetings=meeting_summary["total_meetings"],
        scheduled_count=meeting_summary["scheduled"],
        completed_count=meeting_summary["completed"],
        cancelled_count=0,
    )
    
    resolution_summary_obj = GovernanceResolutionSummary(
        total_resolutions=resolution_summary["total_resolutions"],
        passed_count=resolution_summary["passed"],
        rejected_count=resolution_summary["rejected"],
        pending_implementation=0,
    )
    
    return GovernanceDashboard(
        upcoming_meetings=upcoming_meetings,
        recent_resolutions=recent_resolutions,
        pending_approvals=0,
        unapproved_minutes=unapproved_minutes,
        meeting_summary=meeting_summary_obj,
        resolution_summary=resolution_summary_obj,
    )
