"""
Visitor Management domain models - Registration, check-in/out, approvals.

Domain: Security/Visitor Management
Tables:
  - visitor_registrations: Visitor registration records
  - visitor_logs: Check-in/check-out logs
"""

from datetime import datetime
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member


class VisitorRegistration(Base):
    """Visitor registration record."""

    __tablename__ = "visitor_registrations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    visitor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    visitor_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    visitor_id_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    visitor_id_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    purpose: Mapped[str] = mapped_column(String(255), nullable=False)

    host_member_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE"), nullable=False, index=True
    )

    expected_check_in: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    expected_check_out: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20), default="pending", index=True
    )  # pending, approved, checked_in, checked_out, cancelled

    registered_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    host_member: Mapped["Member"] = relationship(
        "Member", back_populates="visitor_registrations", lazy="selectin"
    )
    logs: Mapped[list["VisitorLog"]] = relationship(
        "VisitorLog", back_populates="registration", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_visitor_status_date", "status", "expected_check_in"),
    )

    def __repr__(self) -> str:
        return f"<VisitorRegistration {self.visitor_name} ({self.status})>"


class VisitorLog(Base):
    """Visitor check-in/check-out log."""

    __tablename__ = "visitor_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    registration_id: Mapped[int] = mapped_column(
        ForeignKey("visitor_registrations.id", ondelete="CASCADE"), nullable=False, index=True
    )

    check_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    check_out_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    checked_in_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    checked_out_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )

    # Relationships
    registration: Mapped[VisitorRegistration] = relationship(
        "VisitorRegistration", back_populates="logs"
    )

    def __repr__(self) -> str:
        return f"<VisitorLog {self.registration_id}>"
