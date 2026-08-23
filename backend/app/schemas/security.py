"""
Security API schemas - Incident, alert, and response models.
"""

from datetime import datetime
from typing import Optional, List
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
    camera_id: Optional[int] = None


class SecurityIncidentCreate(SecurityIncidentBase):
    """Create incident request."""


class SecurityIncidentUpdate(BaseModel):
    """Update incident request."""
    status: Optional[str] = None
    severity: Optional[str] = None
    assigned_to: Optional[str] = None
    resolution_notes: Optional[str] = None


class SecurityIncidentResponse(SecurityIncidentBase):
    """Incident response."""
    id: int
    status: str
    reported_by: Optional[UUID] = None
    reported_at: datetime
    assigned_to: Optional[UUID] = None
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Alert Schemas

class SecurityAlertCreate(BaseModel):
    """Create alert request."""
    incident_id: Optional[int] = None
    alert_type: str
    priority: str = Field("medium")
    title: str
    description: str
    triggered_by: str = Field("manual")


class SecurityAlertUpdate(BaseModel):
    """Update alert request."""
    is_acknowledged: Optional[bool] = None
    is_escalated: Optional[bool] = None
    escalation_reason: Optional[str] = None


class SecurityAlertResponse(BaseModel):
    """Alert response."""
    id: int
    incident_id: Optional[int] = None
    alert_type: str
    priority: str
    title: str
    description: str
    triggered_by: str
    is_acknowledged: bool
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    is_escalated: bool
    escalated_to: Optional[str] = None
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
    is_effective: Optional[bool] = None
    effectiveness_notes: Optional[str] = None


class SecurityResponseDetail(BaseModel):
    """Response detail."""
    id: int
    incident_id: int
    response_type: str
    action_taken: str
    taken_by: Optional[str] = None
    is_effective: Optional[bool] = None
    effectiveness_notes: Optional[str] = None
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
    description: Optional[str] = None
    rtsp_url: Optional[str] = None
    status: str = Field("active", description="active, inactive, maintenance")


class CameraCreate(CameraBase):
    """Create camera request."""


class CameraUpdate(BaseModel):
    """Update camera request."""
    name: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    rtsp_url: Optional[str] = None
    status: Optional[str] = None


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
    member_id: Optional[UUID] = None
    vehicle_number: Optional[str] = None
    entry_time: Optional[datetime] = None
    method: Optional[str] = None


class GateEntryCreate(GateEntryBase):
    """Create gate entry request."""


class GateEntryResponse(GateEntryBase):
    """Gate entry response."""
    id: int
    exit_time: Optional[datetime] = None
    is_inbound: bool = True
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GateCheckout(BaseModel):
    """Gate checkout request."""
    exit_time: datetime


# Patrol Log Schemas

class PatrolLogBase(BaseModel):
    """Base patrol log schema."""
    route_name: Optional[str] = Field(None, max_length=100)
    start_time: datetime = Field(..., description="Patrol start time")
    end_time: Optional[datetime] = None
    checkpoints: Optional[dict] = None
    status: str = Field("in_progress", description="in_progress, completed, missed")


class PatrolLogCreate(PatrolLogBase):
    """Create patrol log request."""


class PatrolLogUpdate(BaseModel):
    """Update patrol log request."""
    notes: Optional[str] = None
    is_complete: Optional[bool] = None


class PatrolLogResponse(PatrolLogBase):
    """Patrol log response."""
    id: int
    guard_id: Optional[UUID] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Visitor Log Schemas

class VisitorLogBase(BaseModel):
    """Base visitor log schema."""
    visitor_registration_id: int
    check_in_at: Optional[datetime] = None
    check_out_at: Optional[datetime] = None
    notes: Optional[str] = None


class VisitorLogCreate(VisitorLogBase):
    """Create visitor log request."""


class VisitorLogUpdate(BaseModel):
    """Update visitor log request."""
    check_out_at: Optional[datetime] = None
    notes: Optional[str] = None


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

    critical_incidents: List[SecurityIncidentResponse] = []
    recent_alerts: List[SecurityAlertResponse] = []
    incident_summary: SecurityIncidentSummary
