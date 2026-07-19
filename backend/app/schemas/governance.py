"""
Governance schemas.

This module defines Pydantic models for governance requests and responses.
Pydantic provides automatic validation and serialization for API data.

The schemas cover:
- Meetings
- Meeting attendees
- Resolutions
- Resolution votes
- Board roles
"""

from datetime import datetime, date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# =========================================================================
# Meeting Schemas
# =========================================================================

class MeetingBase(BaseModel):
    """
    Base meeting schema.

    Contains the common fields for meeting operations.

    Attributes:
        title: Meeting title
        meeting_type: Type of meeting
        scheduled_at: When the meeting is scheduled
        location: Meeting location
        agenda: Meeting agenda
    """

    title: str = Field(..., max_length=255)
    meeting_type: str = Field(..., max_length=50)  # agm, board, committee
    scheduled_at: datetime
    location: Optional[str] = None
    agenda: Optional[str] = None


class MeetingCreate(MeetingBase):
    """Meeting creation schema."""
    pass


class MeetingUpdate(BaseModel):
    """Meeting update schema."""

    title: Optional[str] = None
    meeting_type: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    location: Optional[str] = None
    agenda: Optional[str] = None
    minutes_url: Optional[str] = None
    status: Optional[str] = None


class MeetingResponse(MeetingBase):
    """Meeting response schema."""

    id: int
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    minutes_url: Optional[str] = None
    status: str = "scheduled"
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Meeting Attendee Schemas
# =========================================================================

class MeetingAttendeeBase(BaseModel):
    """
    Base meeting attendee schema.

    Contains the common fields for attendee operations.

    Attributes:
        meeting_id: Foreign key to meetings table
        member_id: Foreign key to members table
    """

    meeting_id: int
    member_id: Optional[UUID] = None


class MeetingAttendeeCreate(MeetingAttendeeBase):
    """Meeting attendee creation schema."""
    pass


class MeetingAttendeeUpdate(BaseModel):
    """Meeting attendee update schema."""

    status: Optional[str] = None
    attended_at: Optional[datetime] = None


class MeetingAttendeeResponse(MeetingAttendeeBase):
    """Meeting attendee response schema."""

    id: int
    status: str = "invited"
    attended_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Resolution Schemas
# =========================================================================

class ResolutionBase(BaseModel):
    """
    Base resolution schema.

    Contains the common fields for resolution operations.

    Attributes:
        meeting_id: Foreign key to meetings table
        title: Resolution title
        description: Resolution description
        resolution_type: Type of resolution
    """

    meeting_id: Optional[int] = None
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    resolution_type: Optional[str] = None


class ResolutionCreate(ResolutionBase):
    """Resolution creation schema."""
    pass


class ResolutionUpdate(BaseModel):
    """Resolution update schema."""

    meeting_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    resolution_type: Optional[str] = None
    status: Optional[str] = None
    required_majority: Optional[str] = None


class ResolutionResponse(ResolutionBase):
    """Resolution response schema."""

    id: int
    status: str = "proposed"
    votes_for: int = 0
    votes_against: int = 0
    votes_abstain: int = 0
    required_majority: str = "simple"
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Resolution Vote Schemas
# =========================================================================

class ResolutionVoteBase(BaseModel):
    """
    Base resolution vote schema.

    Contains the common fields for vote operations.

    Attributes:
        resolution_id: Foreign key to resolutions table
        member_id: Foreign key to members table
        vote: Vote value
    """

    resolution_id: int
    member_id: UUID
    vote: str = Field(..., max_length=20)  # for, against, abstain


class ResolutionVoteCreate(ResolutionVoteBase):
    """Resolution vote creation schema."""
    pass


class ResolutionVoteResponse(ResolutionVoteBase):
    """Resolution vote response schema."""

    id: int
    voted_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Board Role Schemas
# =========================================================================

class BoardRoleBase(BaseModel):
    """
    Base board role schema.

    Contains the common fields for board role operations.

    Attributes:
        member_id: Foreign key to members table
        role_name: Board position name
    """

    member_id: UUID
    role_name: str = Field(..., max_length=50)  # chairperson, treasurer, secretary


class BoardRoleCreate(BoardRoleBase):
    """Board role creation schema."""

    start_date: date
    end_date: Optional[date] = None


class BoardRoleUpdate(BaseModel):
    """Board role update schema."""

    role_name: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: Optional[bool] = None
    permissions: Optional[dict] = None


class BoardRoleResponse(BoardRoleBase):
    """Board role response schema."""

    id: int
    start_date: date
    end_date: Optional[date] = None
    is_active: bool = True
    permissions: Optional[dict] = None
    created_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True