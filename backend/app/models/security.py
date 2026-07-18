"""Security models for CCTV, incidents, and gate control."""

from datetime import datetime
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, DateTime, Boolean, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member


class Camera(Base):
    """CCTV camera model."""

    __tablename__ = "cameras"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    rtsp_url: Mapped[Optional[str]] = mapped_column(String(500))
    onvif_url: Mapped[Optional[str]] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )  # active, inactive, maintenance
    is_ptz: Mapped[bool] = mapped_column(Boolean, default=False)
    capabilities: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    incidents: Mapped[list["SecurityIncident"]] = relationship(
        back_populates="camera", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Camera {self.name}>"


class SecurityIncident(Base):
    """Security incident model."""

    __tablename__ = "security_incidents"

    id: Mapped[int] = mapped_column(primary_key=True)
    camera_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("cameras.id")
    )
    reported_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id")
    )
    incident_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # theft, breach, suspicious, other
    severity: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # low, medium, high, critical
    description: Mapped[Optional[str]] = mapped_column(String(500))
    location: Mapped[Optional[str]] = mapped_column(String(255))
    incident_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(
        String(20), default="open"
    )  # open, investigating, resolved, closed
    evidence_urls: Mapped[Optional[list]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    camera: Mapped[Optional["Camera"]] = relationship(
        back_populates="incidents", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<SecurityIncident {self.id}:{self.incident_type}>"


class GateEntry(Base):
    """Gate entry/exit model."""

    __tablename__ = "gate_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("members.id")
    )
    vehicle_number: Mapped[Optional[str]] = mapped_column(String(50))
    entry_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    exit_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_inbound: Mapped[bool] = mapped_column(Boolean, nullable=False)
    method: Mapped[Optional[str]] = mapped_column(
        String(50)
    )  # rfid, qr, manual, anpr
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    member: Mapped[Optional["Member"]] = relationship(
        back_populates="gate_entries", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<GateEntry {self.id}:{self.entry_time}>"


class PatrolLog(Base):
    """Security patrol log model."""

    __tablename__ = "patrol_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    guard_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id")
    )
    route_name: Mapped[Optional[str]] = mapped_column(String(100))
    start_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    checkpoints: Mapped[Optional[dict]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(
        String(20), default="in_progress"
    )  # in_progress, completed, missed
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<PatrolLog {self.id}:{self.route_name}>"
