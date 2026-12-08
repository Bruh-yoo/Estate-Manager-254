"""
Gate Control domain models - Access management and logging.

Domain: Security/Gate Control
Tables:
  - gate_access: Access permissions
  - gate_access_logs: Access attempt logs
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Boolean, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class GateAccess(Base):
    """Gate access permission."""

    __tablename__ = "gate_access"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    access_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # member, visitor, vehicle, service

    member_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )

    visitor_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("visitor_registrations.id", ondelete="CASCADE"), nullable=True
    )

    vehicle_plate: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)

    access_level: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # restricted, standard, vip

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    granted_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    logs: Mapped[list["GateAccessLog"]] = relationship(
        "GateAccessLog", back_populates="access", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_access_member_active", "member_id", "is_active"),
        Index("idx_access_vehicle_active", "vehicle_plate", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<GateAccess {self.access_type}: {self.member_id or self.vehicle_plate}>"


class GateAccessLog(Base):
    """Gate access attempt log."""

    __tablename__ = "gate_access_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    access_id: Mapped[int] = mapped_column(
        ForeignKey("gate_access.id", ondelete="CASCADE"), nullable=False, index=True
    )

    access_granted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    reason_denied: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    accessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True, default=func.now()
    )

    # Relationships
    access: Mapped[GateAccess] = relationship(
        "GateAccess", back_populates="logs"
    )

    __table_args__ = (
        Index("idx_log_access_date", "access_id", "accessed_at"),
    )

    def __repr__(self) -> str:
        status = "✓" if self.access_granted else "✗"
        return f"<GateAccessLog {status}: {self.accessed_at}>"
