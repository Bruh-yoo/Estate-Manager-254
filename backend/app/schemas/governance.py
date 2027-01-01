"""
Governance API schemas - Meetings, resolutions, votes, minutes.
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# Meeting Schemas


class GovernanceMeetingBase(BaseModel):
    """Base meeting schema."""

    title: str = Field(..., max_length=255)
    description: str | None = None
    meeting_date: datetime
    location: str | None = Field(None, max_length=255)
    meeting_type: str = Field(..., description="board, general, emergency, special")
    expected_attendees: int | None = Field(None, ge=0)
    quorum_required: int = Field(50, ge=0, le=100, description="Percentage")


class GovernanceMeetingCreate(GovernanceMeetingBase):
    """Create meeting request."""


class GovernanceMeetingUpdate(BaseModel):
    """Update meeting request."""

    status: str | None = None
    actual_attendees: int | None = None
    quorum_met: bool | None = None


class GovernanceMeetingResponse(GovernanceMeetingBase):
    """Meeting response."""

    id: int
    status: str
    scheduled_by: str | None = None
    quorum_met: bool | None = None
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
    implementation_deadline: datetime | None = None


class GovernanceResolutionCreate(GovernanceResolutionBase):
    """Create resolution request."""

    meeting_id: int


class GovernanceResolutionUpdate(BaseModel):
    """Update resolution request."""

    status: str | None = None
    implementation_status: str | None = None


class GovernanceResolutionResponse(GovernanceResolutionBase):
    """Resolution response."""

    id: int
    meeting_id: int
    resolution_number: str
    proposed_by: str | None = None
    status: str
    votes_for: int = 0
    votes_against: int = 0
    votes_abstain: int = 0
    passed: bool | None = None
    voting_concluded_at: datetime | None = None
    implementation_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Vote Schemas


class GovernanceVoteCreate(BaseModel):
    """Create vote request."""

    resolution_id: int
    member_id: str | None = None
    vote: str = Field(..., description="yes, no, abstain")
    rationale: str | None = None
    proxy_voter_id: str | None = None


class GovernanceVoteResponse(BaseModel):
    """Vote response."""

    id: int
    resolution_id: int
    voter_id: UUID | str
    vote: str
    rationale: str | None = None
    proxy_voter_id: str | None = None
    voted_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Minutes Schemas


class GovernanceMinutesCreate(BaseModel):
    """Create minutes request."""

    meeting_id: int
    title: str
    content: str
    attendees: str | None = None  # JSON
    agenda_items: str | None = None  # JSON
    action_items: str | None = None  # JSON


class GovernanceMinutesUpdate(BaseModel):
    """Update minutes request."""

    content: str | None = None
    action_items: str | None = None
    approved: bool | None = None


class GovernanceMinutesResponse(BaseModel):
    """Minutes response."""

    id: int
    meeting_id: int
    title: str
    content: str
    attendees: str | None = None
    agenda_items: str | None = None
    action_items: str | None = None
    prepared_by: str | None = None
    approved: bool
    approved_by: str | None = None
    approved_at: datetime | None = None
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
    attendance_average: float | None = None


class GovernanceResolutionSummary(BaseModel):
    """Resolution summary."""

    total_resolutions: int
    passed_count: int
    rejected_count: int
    pending_implementation: int

    by_meeting: dict = Field(default_factory=dict)
    approval_rate: float | None = None


class GovernanceDashboard(BaseModel):
    """Governance dashboard."""

    upcoming_meetings: list[GovernanceMeetingResponse] = []
    recent_resolutions: list[GovernanceResolutionResponse] = []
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
    member_id: UUID | str | None = None
    status: str = Field("invited", description="invited, attended, absent")


class MeetingAttendeeCreate(MeetingAttendeeBase):
    """Create meeting attendee request."""


class MeetingAttendeeUpdate(BaseModel):
    """Update meeting attendee request."""

    status: str | None = None
    attended_at: datetime | None = None


class MeetingAttendeeResponse(MeetingAttendeeBase):
    """Meeting attendee response."""

    id: int
    attended_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Board Role Schemas
# ============================================================================


class GovernanceBoardRoleBase(BaseModel):
    """Base board role schema."""

    member_id: UUID | str
    role_name: str = Field(..., description="chairperson, treasurer, secretary, etc.")
    start_date: date
    end_date: date | None = None
    permissions: dict | None = None


class GovernanceBoardRoleCreate(GovernanceBoardRoleBase):
    """Create board role request."""


class GovernanceBoardRoleUpdate(BaseModel):
    """Update board role request."""

    end_date: date | None = None
    is_active: bool | None = None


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
    location: str | None = Field(None, max_length=255)
    agenda: str | None = None
    status: str | None = "scheduled"


class MeetingUpdate(BaseModel):
    """Update meeting request."""

    title: str | None = None
    meeting_type: str | None = None
    scheduled_at: datetime | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    location: str | None = None
    agenda: str | None = None
    minutes_url: str | None = None
    status: str | None = None


class MeetingResponse(BaseModel):
    """Meeting response for Phase 1 meetings table."""

    id: int
    title: str
    meeting_type: str
    scheduled_at: datetime
    started_at: datetime | None = None
    ended_at: datetime | None = None
    location: str | None = None
    agenda: str | None = None
    minutes_url: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResolutionCreate(BaseModel):
    """Create resolution request."""

    meeting_id: int | None = None
    title: str = Field(..., max_length=255)
    description: str | None = None
    resolution_type: str | None = None
    status: str | None = "proposed"
    required_majority: str | None = "simple"


class ResolutionUpdate(BaseModel):
    """Update resolution request."""

    title: str | None = None
    description: str | None = None
    status: str | None = None
    votes_for: int | None = None
    votes_against: int | None = None
    votes_abstain: int | None = None


class ResolutionResponse(BaseModel):
    """Resolution response for Phase 1 resolutions table."""

    id: int
    meeting_id: int | None = None
    title: str
    description: str | None = None
    resolution_type: str | None = None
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
