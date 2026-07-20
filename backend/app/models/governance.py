"""
Governance domain models - Board meetings, resolutions, voting, and minutes.

Domain: Governance/Meetings
Tables:
  - governance_meetings: Board/general meetings
  - governance_resolutions: Meeting resolutions
  - governance_votes: Voting records
  - governance_minutes: Meeting minutes/notes
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Boolean, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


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
