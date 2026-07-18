"""Visitor management model."""

from datetime import datetime
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member


class VisitorLog(Base):
    """Visitor log model."""

    __tablename__ = "visitor_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    visitor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    visitor_phone: Mapped[Optional[str]] = mapped_column(String(20))
    visitor_id_number: Mapped[Optional[str]] = mapped_column(String(50))
    host_member_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("members.id")
    )
    host_name: Mapped[Optional[str]] = mapped_column(String(255))
    check_in: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    check_out: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    vehicle_number: Mapped[Optional[str]] = mapped_column(String(50))
    purpose: Mapped[Optional[str]] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(
        String(20), default="checked_in"
    )  # checked_in, checked_out, no_show
    qr_code: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    host_member: Mapped[Optional["Member"]] = relationship(
        back_populates="visitor_logs", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<VisitorLog {self.visitor_name}:{self.check_in}>"
