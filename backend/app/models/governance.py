"""
Governance domain models - Meetings, resolutions, voting, board roles, and minutes.

This module merges Phase 1 and Phase 2 governance models.

Phase 1 tables (core governance):
  - meetings: Basic meeting management
  - meeting_attendees: Meeting attendance tracking
  - resolutions: Resolution proposals and outcomes
  - resolution_votes: Member votes on resolutions
  - board_roles: Board member role assignments

Phase 2 tables (extended governance):
  - governance_meetings: Board/general meetings with quorum tracking
  - governance_resolutions: Detailed resolutions with implementation tracking
  - governance_votes: Individual voting records with proxy support
  - governance_minutes: Meeting minutes/notes with approval workflow
"""

from datetime import datetime, date
from typing import Optional, List, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member


# ---------------------------------------------------------------------------
# Phase 1 models
# ---------------------------------------------------------------------------


class Meeting(Base):
    """Meeting model."""

    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1000))
    meeting_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # agm, board, committee
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    @property
    def meeting_date(self):
        return self.scheduled_at

    @meeting_date.setter
    def meeting_date(self, value):
        self.scheduled_at = value
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    location: Mapped[Optional[str]] = mapped_column(String(255))
    agenda: Mapped[Optional[str]] = mapped_column(String(1000))
    minutes_url: Mapped[Optional[str]] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(
        String(20), default="scheduled"
    )  # scheduled, in_progress, completed, cancelled
    expected_attendees: Mapped[Optional[int]] = mapped_column(Integer)
    quorum_required: Mapped[int] = mapped_column(Integer, default=50)
    scheduled_by: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id"))
    quorum_met: Mapped[Optional[bool]] = mapped_column(Boolean)

    @property
    def resolution_count(self):
        return len(self.resolutions)

    @property
    def minutes_approved(self):
        return False # Default for compatibility

    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    attendees: Mapped[list["MeetingAttendee"]] = relationship(
        back_populates="meeting", lazy="selectin"
    )
    resolutions: Mapped[list["Resolution"]] = relationship(
        back_populates="meeting", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Meeting {self.title}:{self.scheduled_at}>"


class MeetingAttendee(Base):
    """Meeting attendee model."""

    __tablename__ = "meeting_attendees"

    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(
        ForeignKey("meetings.id", ondelete="CASCADE")
    )
    member_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("members.id")
    )
    status: Mapped[str] = mapped_column(
        String(20), default="invited"
    )  # invited, attended, absent
    attended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    meeting: Mapped["Meeting"] = relationship(
        back_populates="attendees", lazy="selectin"
    )
    member: Mapped[Optional["Member"]] = relationship(
        back_populates="meeting_attendees", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<MeetingAttendee {self.meeting_id}:{self.member_id}>"


class Resolution(Base):
    """Resolution model."""

    __tablename__ = "resolutions"

    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("meetings.id")
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1000))
    voting_required: Mapped[bool] = mapped_column(Boolean, default=True)
    voting_method: Mapped[str] = mapped_column(String(50), default="majority")
    resolution_type: Mapped[Optional[str]] = mapped_column(
        String(50)
    )  # policy, financial, maintenance, security
    status: Mapped[str] = mapped_column(
        String(20), default="proposed"
    )  # proposed, voting, approved, rejected
    votes_for: Mapped[int] = mapped_column(Integer, default=0)
    votes_against: Mapped[int] = mapped_column(Integer, default=0)
    votes_abstain: Mapped[int] = mapped_column(Integer, default=0)
    required_majority: Mapped[str] = mapped_column(
        String(20), default="simple"
    )  # simple, two_thirds, unanimous
    resolution_number: Mapped[Optional[str]] = mapped_column(String(50))
    proposed_by: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id"))
    votes_for: Mapped[int] = mapped_column(Integer, default=0)
    votes_against: Mapped[int] = mapped_column(Integer, default=0)
    votes_abstain: Mapped[int] = mapped_column(Integer, default=0)
    passed: Mapped[Optional[bool]] = mapped_column(Boolean)
    voting_concluded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    implementation_status: Mapped[str] = mapped_column(String(50), default="pending")
    implementation_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    meeting: Mapped[Optional["Meeting"]] = relationship(
        back_populates="resolutions", lazy="selectin"
    )
    votes: Mapped[list["ResolutionVote"]] = relationship(
        back_populates="resolution", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Resolution {self.title}>"


class ResolutionVote(Base):
    """Resolution vote model."""

    __tablename__ = "resolution_votes"

    id: Mapped[int] = mapped_column(primary_key=True)
    resolution_id: Mapped[int] = mapped_column(
        ForeignKey("resolutions.id", ondelete="CASCADE")
    )
    member_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id")
    )

    @property
    def voter_id(self):
        return str(self.member_id) if self.member_id else None

    @voter_id.setter
    def voter_id(self, value):
        self.member_id = value

    vote: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # for, against, abstain
    rationale: Mapped[Optional[str]] = mapped_column(Text)
    proxy_voter_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id"))
    voted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    resolution: Mapped["Resolution"] = relationship(
        back_populates="votes", lazy="selectin"
    )
    member: Mapped["Member"] = relationship(
        back_populates="resolution_votes", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<ResolutionVote {self.resolution_id}:{self.member_id}>"


class BoardRole(Base):
    """Board role model."""

    __tablename__ = "board_roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE")
    )
    role_name: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # chairperson, treasurer, secretary, etc.
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    permissions: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    member: Mapped["Member"] = relationship(
        back_populates="board_roles", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<BoardRole {self.role_name}:{self.member_id}>"


# ---------------------------------------------------------------------------
# Phase 2 models
# ---------------------------------------------------------------------------


class GovernanceMeeting(Base):
    """Board or general meeting."""

    __tablename__ = "governance_meetings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    meeting_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    meeting_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # board, general, emergency, special

    status: Mapped[str] = mapped_column(
        String(20), default="scheduled", index=True
    )  # scheduled, in_progress, completed, cancelled

    scheduled_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    expected_attendees: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    actual_attendees: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    quorum_required: Mapped[int] = mapped_column(Integer, default=50)  # percentage
    quorum_met: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    resolutions: Mapped[List["GovernanceResolution"]] = relationship(
        "GovernanceResolution", back_populates="meeting", cascade="all, delete-orphan"
    )
    minutes: Mapped[List["GovernanceMinutes"]] = relationship(
        "GovernanceMinutes", back_populates="meeting", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_meeting_date_type", "meeting_date", "meeting_type"),
    )

    def __repr__(self) -> str:
        return f"<GovernanceMeeting {self.id}: {self.title} ({self.meeting_date})>"


class GovernanceResolution(Base):
    """Resolution proposed and voted on in meeting."""

    __tablename__ = "governance_resolutions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    meeting_id: Mapped[int] = mapped_column(
        ForeignKey("governance_meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )

    resolution_number: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # e.g., RES-2026-001

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    proposed_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    status: Mapped[str] = mapped_column(
        String(20), default="proposed", index=True
    )  # proposed, discussion, voting, passed, rejected, withdrawn

    voting_required: Mapped[bool] = mapped_column(Boolean, default=True)
    voting_method: Mapped[str] = mapped_column(
        String(50), default="majority"
    )  # majority, consensus, supermajority

    votes_for: Mapped[int] = mapped_column(Integer, default=0)
    votes_against: Mapped[int] = mapped_column(Integer, default=0)
    votes_abstain: Mapped[int] = mapped_column(Integer, default=0)

    passed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    voting_concluded_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    implementation_deadline: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    implementation_status: Mapped[str] = mapped_column(
        String(50), default="pending"
    )  # pending, in_progress, completed

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    meeting: Mapped[GovernanceMeeting] = relationship(
        "GovernanceMeeting", back_populates="resolutions"
    )
    votes: Mapped[List["GovernanceVote"]] = relationship(
        "GovernanceVote", back_populates="resolution", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_resolution_meeting_number", "meeting_id", "resolution_number"),
    )

    def __repr__(self) -> str:
        return f"<GovernanceResolution {self.resolution_number}: {self.title}>"


class GovernanceVote(Base):
    """Individual vote on a resolution."""

    __tablename__ = "governance_votes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    resolution_id: Mapped[int] = mapped_column(
        ForeignKey("governance_resolutions.id", ondelete="CASCADE"), nullable=False, index=True
    )

    voter_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    vote: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # yes, no, abstain

    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    proxy_voter_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )  # If voted by proxy

    voted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )

    # Relationships
    resolution: Mapped[GovernanceResolution] = relationship(
        "GovernanceResolution", back_populates="votes"
    )

    __table_args__ = (
        Index("idx_vote_resolution_voter", "resolution_id", "voter_id"),
    )

    def __repr__(self) -> str:
        return f"<GovernanceVote {self.voter_id}: {self.vote}>"


class GovernanceMinutes(Base):
    """Meeting minutes/notes."""

    __tablename__ = "governance_minutes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    meeting_id: Mapped[int] = mapped_column(
        ForeignKey("governance_meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    attendees: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array

    agenda_items: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    action_items: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON

    prepared_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    approved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    approved_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    meeting: Mapped[GovernanceMeeting] = relationship(
        "GovernanceMeeting", back_populates="minutes"
    )

    __table_args__ = (
        Index("idx_minutes_meeting_approved", "meeting_id", "approved"),
    )

    def __repr__(self) -> str:
        return f"<GovernanceMinutes {self.id}: {self.title}>"
