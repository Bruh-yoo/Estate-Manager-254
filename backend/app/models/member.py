"""Member model for estate members."""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, Boolean, Date, DateTime, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.property import PlotOwner, Tenant
    from app.models.finance import Contribution, Payment
    from app.models.visitor import VisitorLog
    from app.models.security import GateEntry
    from app.models.governance import MeetingAttendee, ResolutionVote, BoardRole


class Member(Base):
    """Member model extending user profile."""

    __tablename__ = "members"

    id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    member_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    id_number: Mapped[Optional[str]] = mapped_column(String(50))
    kra_pin: Mapped[Optional[str]] = mapped_column(String(50))
    address: Mapped[Optional[str]] = mapped_column(String)
    emergency_contact: Mapped[Optional[dict]] = mapped_column(JSON)
    family_members: Mapped[Optional[list]] = mapped_column(JSON)
    vehicles: Mapped[Optional[list]] = mapped_column(JSON)
    membership_start: Mapped[Optional[date]] = mapped_column(Date)
    membership_end: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )  # active, inactive, suspended
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="member", lazy="selectin")
    plot_ownerships: Mapped[list["PlotOwner"]] = relationship(
        back_populates="member", lazy="selectin"
    )
    tenants: Mapped[list["Tenant"]] = relationship(back_populates="member", lazy="selectin")
    contributions: Mapped[list["Contribution"]] = relationship(
        back_populates="member", lazy="selectin"
    )
    payments: Mapped[list["Payment"]] = relationship(back_populates="member", lazy="selectin")
    visitor_logs: Mapped[list["VisitorLog"]] = relationship(
        back_populates="host_member", lazy="selectin"
    )
    gate_entries: Mapped[list["GateEntry"]] = relationship(
        back_populates="member", lazy="selectin"
    )
    meeting_attendees: Mapped[list["MeetingAttendee"]] = relationship(
        back_populates="member", lazy="selectin"
    )
    resolution_votes: Mapped[list["ResolutionVote"]] = relationship(
        back_populates="member", lazy="selectin"
    )
    board_roles: Mapped[list["BoardRole"]] = relationship(
        back_populates="member", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Member {self.member_number}>"
