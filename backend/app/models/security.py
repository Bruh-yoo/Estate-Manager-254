"""
Security domain models - Incident management, alerts, and security operations.

Domain: Security/Operations
Tables:
  - security_incidents: Reported incidents
  - security_alerts: Generated alerts
  - security_responses: Response actions taken
  - security_logs: Audit trail of security events
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Boolean, func, Index, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class SecurityIncident(Base):
    """Security incident report."""

    __tablename__ = "security_incidents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    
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
