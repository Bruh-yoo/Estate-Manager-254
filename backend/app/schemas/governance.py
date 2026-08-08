"""
Governance API schemas - Meetings, resolutions, votes, minutes.
"""

from datetime import datetime, date
from typing import Optional, List, Union
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


# Meeting Schemas

class GovernanceMeetingBase(BaseModel):
    """Base meeting schema."""
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    meeting_date: datetime
    location: Optional[str] = Field(None, max_length=255)
    meeting_type: str = Field(..., description="board, general, emergency, special")
    expected_attendees: Optional[int] = Field(None, ge=0)
    quorum_required: int = Field(50, ge=0, le=100, description="Percentage")


class GovernanceMeetingCreate(GovernanceMeetingBase):
    """Create meeting request."""


class GovernanceMeetingUpdate(BaseModel):
    """Update meeting request."""
    status: Optional[str] = None
    actual_attendees: Optional[int] = None
    quorum_met: Optional[bool] = None


class GovernanceMeetingResponse(GovernanceMeetingBase):
    """Meeting response."""
    id: int
    status: str
    scheduled_by: Optional[str] = None
    quorum_met: Optional[bool] = None
    resolution_count: int = 0
    minutes_approved: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Resolution Schemas

class GovernanceResolutionBase(BaseModel):
    """Base resolution schema."""
    title: str = Field(..., max_length=255)
    description: str
    voting_required: bool = True
    voting_method: str = Field("majority", description="majority, consensus, supermajority")
    implementation_deadline: Optional[datetime] = None


class GovernanceResolutionCreate(GovernanceResolutionBase):
    """Create resolution request."""
    meeting_id: int


class GovernanceResolutionUpdate(BaseModel):
    """Update resolution request."""
    status: Optional[str] = None
    implementation_status: Optional[str] = None


class GovernanceResolutionResponse(GovernanceResolutionBase):
    """Resolution response."""
    id: int
    meeting_id: int
    resolution_number: str
    proposed_by: Optional[str] = None
    status: str
    votes_for: int = 0
    votes_against: int = 0
    votes_abstain: int = 0
    passed: Optional[bool] = None
    voting_concluded_at: Optional[datetime] = None
    implementation_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Vote Schemas

class GovernanceVoteCreate(BaseModel):
    """Create vote request."""
    resolution_id: int
    member_id: Optional[str] = None
    vote: str = Field(..., description="yes, no, abstain")
    rationale: Optional[str] = None
    proxy_voter_id: Optional[str] = None


class GovernanceVoteResponse(BaseModel):
    """Vote response."""
    id: int
    resolution_id: int
    voter_id: Union[UUID, str]
    vote: str
    rationale: Optional[str] = None
    proxy_voter_id: Optional[str] = None
    voted_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Minutes Schemas

class GovernanceMinutesCreate(BaseModel):
    """Create minutes request."""
    meeting_id: int
    title: str
    content: str
    attendees: Optional[str] = None  # JSON
    agenda_items: Optional[str] = None  # JSON
    action_items: Optional[str] = None  # JSON


class GovernanceMinutesUpdate(BaseModel):
    """Update minutes request."""
    content: Optional[str] = None
    action_items: Optional[str] = None
    approved: Optional[bool] = None


class GovernanceMinutesResponse(BaseModel):
    """Minutes response."""
    id: int
    meeting_id: int
    title: str
    content: str
    attendees: Optional[str] = None
    agenda_items: Optional[str] = None
    action_items: Optional[str] = None
    prepared_by: Optional[str] = None
    approved: bool
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Report Schemas

class GovernanceMeetingSummary(BaseModel):
    """Meeting summary."""
    total_meetings: int
    scheduled_count: int
    completed_count: int
    cancelled_count: int

    by_type: dict = Field(default_factory=dict)
    attendance_average: Optional[float] = None


class GovernanceResolutionSummary(BaseModel):
    """Resolution summary."""
    total_resolutions: int
    passed_count: int
    rejected_count: int
    pending_implementation: int

    by_meeting: dict = Field(default_factory=dict)
    approval_rate: Optional[float] = None


class GovernanceDashboard(BaseModel):
    """Governance dashboard."""
    upcoming_meetings: List[GovernanceMeetingResponse] = []
    recent_resolutions: List[GovernanceResolutionResponse] = []
    pending_approvals: int
    unapproved_minutes: int

    meeting_summary: GovernanceMeetingSummary
    resolution_summary: GovernanceResolutionSummary


# ============================================================================
# Meeting Attendee Schemas (for Phase 1 Meeting model)
# ============================================================================

class MeetingAttendeeBase(BaseModel):
    """Base meeting attendee schema."""
    meeting_id: int
    member_id: Optional[Union[UUID, str]] = None
    status: str = Field("invited", description="invited, attended, absent")


class MeetingAttendeeCreate(MeetingAttendeeBase):
    """Create meeting attendee request."""


class MeetingAttendeeUpdate(BaseModel):
    """Update meeting attendee request."""
    status: Optional[str] = None
    attended_at: Optional[datetime] = None


class MeetingAttendeeResponse(MeetingAttendeeBase):
    """Meeting attendee response."""
    id: int
    attended_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Board Role Schemas
# ============================================================================

class GovernanceBoardRoleBase(BaseModel):
    """Base board role schema."""
    member_id: Union[UUID, str]
    role_name: str = Field(..., description="chairperson, treasurer, secretary, etc.")
    start_date: date
    end_date: Optional[date] = None
    permissions: Optional[dict] = None


class GovernanceBoardRoleCreate(GovernanceBoardRoleBase):
    """Create board role request."""


class GovernanceBoardRoleUpdate(BaseModel):
    """Update board role request."""
    end_date: Optional[date] = None
    is_active: Optional[bool] = None


class GovernanceBoardRoleResponse(GovernanceBoardRoleBase):
    """Board role response."""
    id: int
    is_active: bool = True
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Phase 1 Meeting / Resolution schemas (match ORM models in models/governance.py)
# ============================================================================

class MeetingCreate(BaseModel):
    """Create meeting request for Phase 1 meetings table."""
    title: str = Field(..., max_length=255)
    meeting_type: str = Field(..., max_length=50)
    scheduled_at: datetime
    location: Optional[str] = Field(None, max_length=255)
    agenda: Optional[str] = None
    status: Optional[str] = "scheduled"


class MeetingUpdate(BaseModel):
    """Update meeting request."""
    title: Optional[str] = None
    meeting_type: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    location: Optional[str] = None
    agenda: Optional[str] = None
    minutes_url: Optional[str] = None
    status: Optional[str] = None


class MeetingResponse(BaseModel):
    """Meeting response for Phase 1 meetings table."""
    id: int
    title: str
    meeting_type: str
    scheduled_at: datetime
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    location: Optional[str] = None
    agenda: Optional[str] = None
    minutes_url: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResolutionCreate(BaseModel):
    """Create resolution request."""
    meeting_id: Optional[int] = None
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    resolution_type: Optional[str] = None
    status: Optional[str] = "proposed"
    required_majority: Optional[str] = "simple"


class ResolutionUpdate(BaseModel):
    """Update resolution request."""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    votes_for: Optional[int] = None
    votes_against: Optional[int] = None
    votes_abstain: Optional[int] = None


class ResolutionResponse(BaseModel):
    """Resolution response for Phase 1 resolutions table."""
    id: int
    meeting_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    resolution_type: Optional[str] = None
    status: str
    votes_for: int = 0
    votes_against: int = 0
    votes_abstain: int = 0
    required_majority: str = "simple"
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResolutionVoteCreate(BaseModel):
    """Create vote request."""
    member_id: UUID
    vote: str = Field(..., description="for, against, abstain")


class ResolutionVoteResponse(BaseModel):
    """Vote response."""
    id: int
    resolution_id: int
    member_id: UUID
    vote: str
    voted_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Board Role aliases
BoardRoleCreate = GovernanceBoardRoleCreate
BoardRoleUpdate = GovernanceBoardRoleUpdate
BoardRoleResponse = GovernanceBoardRoleResponse
