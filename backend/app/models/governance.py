"""Governance models for meetings, resolutions, and board roles."""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, DateTime, Date, Integer, Boolean, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member


class Meeting(Base):
    """Meeting model."""

    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    meeting_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # agm, board, committee
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    location: Mapped[Optional[str]] = mapped_column(String(255))
    agenda: Mapped[Optional[str]] = mapped_column(String(1000))
    minutes_url: Mapped[Optional[str]] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(
        String(20), default="scheduled"
    )  # scheduled, in_progress, completed, cancelled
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
    vote: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # for, against, abstain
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
