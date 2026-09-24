"""
Member model for estate members.

This module defines the Member model which extends the User model
with estate-specific information. A Member represents a person who
owns or lives in a property within the estate.

The Member model includes:
- Personal identification (member number, ID number, KRA PIN)
- Contact information (address, emergency contact)
- Family and vehicle information
- Membership status and dates
- Relationships to properties, contributions, payments, and more
"""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, Date, DateTime, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

# TYPE_CHECKING imports prevent circular dependencies
if TYPE_CHECKING:
    from app.models.estate import Estate
    from app.models.user import User
    from app.models.property import PlotOwner, Tenant
    from app.models.finance import Contribution, Payment
    from app.models.visitor import VisitorRegistration
    from app.models.security import GateEntry
    from app.models.governance import MeetingAttendee, ResolutionVote, BoardRole
    from app.models.maintenance import MaintenanceRequest


class Member(Base):
    """
    Member model extending user profile.

    Represents a member of the estate community. Each member has
    a one-to-one relationship with a User account and can own
    multiple properties or be a tenant.

    Attributes:
        id: UUID primary key (also foreign key to users)
        member_number: Unique estate-issued member number
        id_number: National ID number
        kra_pin: Kenya Revenue Authority PIN
        address: Physical address
        emergency_contact: JSON with emergency contact details
        family_members: JSON array of family member information
        vehicles: JSON array of vehicle information
        membership_start: When membership began
        membership_end: When membership ended (if applicable)
        status: Member status (active, inactive, suspended)
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        user: The associated User account
        plot_ownerships: Properties owned by this member
        tenants: Tenant records for this member
        contributions: Contributions made by this member
        payments: Payments made by this member
        visitor_logs: Visitors hosted by this member
        gate_entries: Gate access records for this member
        meeting_attendees: Meeting attendance records
        resolution_votes: Votes on resolutions
        board_roles: Board positions held by this member
    """

    __tablename__ = "members"

    # Primary key is also a foreign key to users (one-to-one)
    id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    # Estate-specific identification
    member_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    # Identification documents
    id_number: Mapped[Optional[str]] = mapped_column(String(50))
    kra_pin: Mapped[Optional[str]] = mapped_column(String(50))

    # Contact information
    address: Mapped[Optional[str]] = mapped_column(String)

    # JSON fields for flexible data storage
    # emergency_contact: {"name": str, "phone": str, "relationship": str}
    emergency_contact: Mapped[Optional[dict]] = mapped_column(JSON)

    # family_members: [{"name": str, "dob": date, "relationship": str}]
    family_members: Mapped[Optional[list]] = mapped_column(JSON)

    # vehicles: [{"number": str, "make": str, "model": str}]
    vehicles: Mapped[Optional[list]] = mapped_column(JSON)

    # Membership dates
    membership_start: Mapped[Optional[date]] = mapped_column(Date)
    membership_end: Mapped[Optional[date]] = mapped_column(Date)

    # Estate/tenant scoping (nullable for legacy rows)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Status: active, inactive, suspended
    status: Mapped[str] = mapped_column(
        String(20),
        default="active"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="member", lazy="selectin")
    estate: Mapped[Optional["Estate"]] = relationship("Estate", back_populates="members", lazy="selectin")

    # Property relationships
    plot_ownerships: Mapped[list["PlotOwner"]] = relationship(
        back_populates="member",
        lazy="selectin"
    )
    tenants: Mapped[list["Tenant"]] = relationship(
        back_populates="member",
        lazy="selectin"
    )

    # Financial relationships
    contributions: Mapped[list["Contribution"]] = relationship(
        back_populates="member",
        lazy="selectin"
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="member",
        lazy="selectin"
    )

    # Security relationships
    visitor_registrations: Mapped[list["VisitorRegistration"]] = relationship(
        "VisitorRegistration",
        back_populates="host_member",
        lazy="selectin",
    )
    gate_entries: Mapped[list["GateEntry"]] = relationship(
        back_populates="member",
        lazy="selectin"
    )

    # Governance relationships
    meeting_attendees: Mapped[list["MeetingAttendee"]] = relationship(
        back_populates="member",
        lazy="selectin"
    )
    resolution_votes: Mapped[list["ResolutionVote"]] = relationship(
        back_populates="member",
        lazy="selectin"
    )
    board_roles: Mapped[list["BoardRole"]] = relationship(
        back_populates="member",
        lazy="selectin"
    )

    # Maintenance relationships
    maintenance_requests: Mapped[list["MaintenanceRequest"]] = relationship(
        "MaintenanceRequest",
        back_populates="member",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Member {self.member_number}>"
