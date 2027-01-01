"""
Security API schemas - Incident, alert, and response models.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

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
    camera_id: int | None = None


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
    reported_by: UUID | None = None
    reported_at: datetime
    assigned_to: UUID | None = None
    resolved_at: datetime | None = None
    resolution_notes: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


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

    model_config = ConfigDict(from_attributes=True)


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

    model_config = ConfigDict(from_attributes=True)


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


# Camera Schemas


class CameraBase(BaseModel):
    """Base camera schema."""

    name: str = Field(..., max_length=255)
    location: str = Field(..., max_length=255)
    description: str | None = None
    rtsp_url: str | None = None
    status: str = Field("active", description="active, inactive, maintenance")


class CameraCreate(CameraBase):
    """Create camera request."""


class CameraUpdate(BaseModel):
    """Update camera request."""

    name: str | None = None
    location: str | None = None
    description: str | None = None
    rtsp_url: str | None = None
    status: str | None = None


class CameraResponse(CameraBase):
    """Camera response."""

    id: int
    is_ptz: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Gate Entry Schemas


class GateEntryBase(BaseModel):
    """Base gate entry schema."""

    member_id: UUID | None = None
    vehicle_number: str | None = None
    entry_time: datetime | None = None
    method: str | None = None


class GateEntryCreate(GateEntryBase):
    """Create gate entry request."""


class GateEntryResponse(GateEntryBase):
    """Gate entry response."""

    id: int
    exit_time: datetime | None = None
    is_inbound: bool = True
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GateCheckout(BaseModel):
    """Gate checkout request."""

    exit_time: datetime


# Patrol Log Schemas


class PatrolLogBase(BaseModel):
    """Base patrol log schema."""

    route_name: str | None = Field(None, max_length=100)
    start_time: datetime = Field(..., description="Patrol start time")
    end_time: datetime | None = None
    checkpoints: dict | None = None
    status: str = Field("in_progress", description="in_progress, completed, missed")


class PatrolLogCreate(PatrolLogBase):
    """Create patrol log request."""


class PatrolLogUpdate(BaseModel):
    """Update patrol log request."""

    notes: str | None = None
    is_complete: bool | None = None


class PatrolLogResponse(PatrolLogBase):
    """Patrol log response."""

    id: int
    guard_id: UUID | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Visitor Log Schemas


class VisitorLogBase(BaseModel):
    """Base visitor log schema."""

    visitor_registration_id: int
    check_in_at: datetime | None = None
    check_out_at: datetime | None = None
    notes: str | None = None


class VisitorLogCreate(VisitorLogBase):
    """Create visitor log request."""


class VisitorLogUpdate(BaseModel):
    """Update visitor log request."""

    check_out_at: datetime | None = None
    notes: str | None = None


class VisitorLogResponse(VisitorLogBase):
    """Visitor log response."""

    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Report Schemas


class SecurityDashboard(BaseModel):
    """Security dashboard data."""

    total_incidents: int
    open_incidents: int
    unacknowledged_alerts: int
    pending_responses: int

    critical_incidents: list[SecurityIncidentResponse] = []
    recent_alerts: list[SecurityAlertResponse] = []
    incident_summary: SecurityIncidentSummary
