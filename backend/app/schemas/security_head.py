"""
Security API schemas - Incident, alert, and response models.
"""

from datetime import datetime

from pydantic import BaseModel, Field

# Incident Schemas


class SecurityIncidentBase(BaseModel):
    """Base incident schema."""

    incident_type: str = Field(..., description="Incident type")
    severity: str = Field(..., description="critical, high, medium, low")
    location: str = Field(..., description="Location of incident")
    description: str = Field(..., description="Detailed description")
    occurred_at: datetime = Field(..., description="When incident occurred")
    witness_count: int = Field(0, ge=0, description="Number of witnesses")
    evidence_count: int = Field(0, ge=0, description="Pieces of evidence")


class SecurityIncidentCreate(SecurityIncidentBase):
    """Create incident request."""


class SecurityIncidentUpdate(BaseModel):
    """Update incident request."""

    status: str | None = None
    severity: str | None = None
    assigned_to: str | None = None
    resolution_notes: str | None = None


class SecurityIncidentResponse(SecurityIncidentBase):
    """Incident response."""

    id: int
    status: str
    reported_by: str | None = None
    reported_at: datetime
    assigned_to: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    alert_count: int = 0
    response_count: int = 0

    class Config:
        from_attributes = True


# Alert Schemas


class SecurityAlertCreate(BaseModel):
    """Create alert request."""

    incident_id: int | None = None
    alert_type: str
    priority: str = Field("medium")
    title: str
    description: str
    triggered_by: str = Field("manual")


class SecurityAlertUpdate(BaseModel):
    """Update alert request."""

    is_acknowledged: bool | None = None
    is_escalated: bool | None = None
    escalation_reason: str | None = None


class SecurityAlertResponse(BaseModel):
    """Alert response."""

    id: int
    incident_id: int | None = None
    alert_type: str
    priority: str
    title: str
    description: str
    triggered_by: str
    is_acknowledged: bool
    acknowledged_by: str | None = None
    acknowledged_at: datetime | None = None
    is_escalated: bool
    escalated_to: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Response Schemas


class SecurityResponseCreate(BaseModel):
    """Create response request."""

    incident_id: int
    response_type: str = Field(..., description="immediate, follow_up, preventive")
    action_taken: str


class SecurityResponseUpdate(BaseModel):
    """Update response request."""

    is_effective: bool | None = None
    effectiveness_notes: str | None = None


class SecurityResponseDetail(BaseModel):
    """Response detail."""

    id: int
    incident_id: int
    response_type: str
    action_taken: str
    taken_by: str | None = None
    is_effective: bool | None = None
    effectiveness_notes: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Report Schemas


class SecurityIncidentSummary(BaseModel):
    """Incident summary."""

    total_incidents: int
    open_count: int
    investigating_count: int
    resolved_count: int
    closed_count: int

    critical_count: int
    high_count: int
    medium_count: int
    low_count: int

    by_type: dict = Field(default_factory=dict)
    by_location: dict = Field(default_factory=dict)
    trend_last_30_days: int


class SecurityDashboard(BaseModel):
    """Security dashboard data."""

    total_incidents: int
    open_incidents: int
    unacknowledged_alerts: int
    pending_responses: int

    critical_incidents: list[SecurityIncidentResponse] = []
    recent_alerts: list[SecurityAlertResponse] = []
    incident_summary: SecurityIncidentSummary
