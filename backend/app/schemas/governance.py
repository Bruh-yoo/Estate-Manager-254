"""
Governance API schemas - Meetings, resolutions, votes, minutes.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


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
    pass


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
    
    class Config:
        from_attributes = True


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
    
    class Config:
        from_attributes = True


# Vote Schemas

class GovernanceVoteCreate(BaseModel):
    """Create vote request."""
    resolution_id: int
    vote: str = Field(..., description="yes, no, abstain")
    rationale: Optional[str] = None
    proxy_voter_id: Optional[str] = None


class GovernanceVoteResponse(BaseModel):
    """Vote response."""
    id: int
    resolution_id: int
    voter_id: str
    vote: str
    rationale: Optional[str] = None
    proxy_voter_id: Optional[str] = None
    voted_at: datetime
    
    class Config:
        from_attributes = True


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
    
    class Config:
        from_attributes = True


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
