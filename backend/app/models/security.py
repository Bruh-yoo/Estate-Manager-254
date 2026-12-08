"""
Security domain models - Unified security module (Phase 1 + Phase 2).

Combines Phase 1 physical-security models (CCTV cameras, gate access control,
patrol logging) with Phase 2 incident-management models (incidents, alerts,
response actions, audit logs).

Domain: Security/Operations
Tables:
  Phase 1:
  - cameras: CCTV camera registry
  - gate_entries: Gate entry/exit access records
  - patrol_logs: Security guard patrol logs

  Phase 2:
  - security_incidents: Reported incidents (supersedes Phase 1 SecurityIncident)
  - security_alerts: Generated alerts
  - security_responses: Response actions taken
  - security_logs: Audit trail of security events
"""

from datetime import datetime
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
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
# Phase 1 models – Physical security
# ---------------------------------------------------------------------------


class Camera(Base):
    """CCTV camera model."""

    __tablename__ = "cameras"

    id: Mapped[int] = mapped_column(primary_key=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )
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


class GateEntry(Base):
    """Gate entry/exit model."""

    __tablename__ = "gate_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )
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
    """Security patrol log model.

    Schema contract (PatrolLogCreate/PatrolLogResponse) uses:
      area, patrol_type, patrol_time, is_complete, notes.
    Legacy Phase-1 fields (route_name, start_time, end_time, status) are
    retained as optional for backward compatibility.
    """

    __tablename__ = "patrol_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Schema-contract fields
    area: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    patrol_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="regular"
    )  # regular, special, emergency
    patrol_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )
    is_complete: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Legacy Phase-1 fields (kept optional for backward compatibility)
    guard_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id")
    )
    route_name: Mapped[Optional[str]] = mapped_column(String(100))
    start_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    checkpoints: Mapped[Optional[dict]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(
        String(20), default="in_progress"
    )  # in_progress, completed, missed

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<PatrolLog {self.id}:{self.area or self.route_name}>"


# ---------------------------------------------------------------------------
# Phase 2 models – Incident management & operations
# ---------------------------------------------------------------------------


# NOTE: This SecurityIncident class is the Phase 2 version and supersedes
# the simpler Phase 1 SecurityIncident.  It adds severity/status indexes,
# assigned_to, evidence_count, witness_count, resolution tracking, and
# relationships to SecurityAlert / SecurityResponse.  The Phase 1 camera_id
# foreign-key is retained so cameras can still be linked to incidents.
class SecurityIncident(Base):
    """Security incident report."""

    __tablename__ = "security_incidents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Retained from Phase 1 – optional link to a camera
    camera_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("cameras.id"), nullable=True, index=True
    )

    incident_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # theft, breach, assault, trespassing, vandalism, other

    severity: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )  # critical, high, medium, low

    location: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    reported_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    reported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    status: Mapped[str] = mapped_column(
        String(20), default="open", index=True
    )  # open, investigating, resolved, closed

    evidence_count: Mapped[int] = mapped_column(Integer, default=0)
    witness_count: Mapped[int] = mapped_column(Integer, default=0)

    assigned_to: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    camera: Mapped[Optional["Camera"]] = relationship(
        "Camera", back_populates="incidents", lazy="selectin"
    )
    alerts: Mapped[list["SecurityAlert"]] = relationship(
        "SecurityAlert", back_populates="incident", cascade="all, delete-orphan"
    )
    responses: Mapped[list["SecurityResponse"]] = relationship(
        "SecurityResponse", back_populates="incident", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_incident_severity_status", "severity", "status"),
        Index("idx_incident_reported_date", "reported_at"),
    )

    def __repr__(self) -> str:
        return f"<SecurityIncident {self.id}: {self.incident_type} ({self.severity})>"


class SecurityAlert(Base):
    """Generated security alert from incident or event."""

    __tablename__ = "security_alerts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    incident_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("security_incidents.id", ondelete="CASCADE"), nullable=True, index=True
    )

    alert_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # suspicious_activity, unauthorized_access, system_breach, etc.

    priority: Mapped[str] = mapped_column(
        String(20), default="medium", index=True
    )  # critical, high, medium, low

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    triggered_by: Mapped[str] = mapped_column(String(100), nullable=False)
    # manual, automated, ai_detection

    is_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    acknowledged_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    is_escalated: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    escalated_to: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    escalation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    incident: Mapped[Optional["SecurityIncident"]] = relationship(
        "SecurityIncident", back_populates="alerts"
    )

    __table_args__ = (
        Index("idx_alert_priority_acknowledged", "priority", "is_acknowledged"),
    )

    def __repr__(self) -> str:
        return f"<SecurityAlert {self.id}: {self.alert_type} ({self.priority})>"


class SecurityResponse(Base):
    """Response action taken to security incident."""

    __tablename__ = "security_responses"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    incident_id: Mapped[int] = mapped_column(
        ForeignKey("security_incidents.id", ondelete="CASCADE"), nullable=False, index=True
    )

    response_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # immediate, follow_up, preventive

    action_taken: Mapped[str] = mapped_column(Text, nullable=False)

    taken_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    is_effective: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    effectiveness_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    incident: Mapped[SecurityIncident] = relationship(
        "SecurityIncident", back_populates="responses"
    )

    def __repr__(self) -> str:
        return f"<SecurityResponse {self.id}: {self.response_type}>"


class SecurityLog(Base):
    """Audit trail for security events."""

    __tablename__ = "security_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # incident_created, alert_generated, response_taken, escalated, etc.

    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # SecurityIncident, SecurityAlert, SecurityResponse

    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)

    actor_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON

    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        Index("idx_log_event_date", "event_type", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<SecurityLog {self.event_type}: {self.entity_type}/{self.entity_id}>"
