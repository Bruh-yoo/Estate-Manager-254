"""
Security schemas.

This module defines Pydantic models for security requests and responses.
Pydantic provides automatic validation and serialization for API data.

The schemas cover:
- Security incidents
- CCTV cameras
- Gate entry/exit
- Patrol logs
- Visitor logs
"""

from datetime import datetime, date
from typing import Optional, Any
from uuid import UUID

from pydantic import BaseModel, Field


# =========================================================================
# Camera Schemas
# =========================================================================

class CameraBase(BaseModel):
    """
    Base camera schema.

    Contains the common fields for camera operations.

    Attributes:
        name: Camera name
        location: Camera location
        description: Optional description
        rtsp_url: RTSP stream URL
        onvif_url: ONVIF configuration URL
        is_ptz: Whether camera supports PTZ
        capabilities: Camera capabilities as JSON
    """

    name: str = Field(..., max_length=100)
    location: str = Field(..., max_length=255)
    description: Optional[str] = None
    rtsp_url: Optional[str] = None
    onvif_url: Optional[str] = None
    is_ptz: Optional[bool] = False
    capabilities: Optional[dict] = None


class CameraCreate(CameraBase):
    """Camera creation schema."""
    pass


class CameraUpdate(BaseModel):
    """Camera update schema with all optional fields."""

    name: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    rtsp_url: Optional[str] = None
    onvif_url: Optional[str] = None
    status: Optional[str] = None
    is_ptz: Optional[bool] = None
    capabilities: Optional[dict] = None


class CameraResponse(CameraBase):
    """Camera response schema."""

    id: int
    status: str = "active"
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Security Incident Schemas
# =========================================================================

class SecurityIncidentBase(BaseModel):
    """
    Base security incident schema.

    Contains the common fields for incident operations.

    Attributes:
        camera_id: Optional foreign key to cameras table
        reported_by: User who reported the incident
        incident_type: Type of incident
        severity: Severity level
        description: Incident description
        location: Incident location
        incident_time: When incident occurred
    """

    camera_id: Optional[int] = None
    reported_by: Optional[UUID] = None
    incident_type: str = Field(..., max_length=50)  # theft, breach, suspicious, other
    severity: str = Field(..., max_length=20)  # low, medium, high, critical
    description: Optional[str] = None
    location: Optional[str] = None
    incident_time: datetime


class SecurityIncidentCreate(SecurityIncidentBase):
    """Security incident creation schema."""
    pass


class SecurityIncidentUpdate(BaseModel):
    """Security incident update schema."""

    camera_id: Optional[int] = None
    incident_type: Optional[str] = None
    severity: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
    evidence_urls: Optional[list] = None


class SecurityIncidentResponse(SecurityIncidentBase):
    """Security incident response schema."""

    id: int
    status: str = "open"
    evidence_urls: Optional[list] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Gate Entry Schemas
# =========================================================================

class GateEntryBase(BaseModel):
    """
    Base gate entry schema.

    Contains the common fields for gate operations.

    Attributes:
        member_id: Foreign key to members table
        vehicle_number: Vehicle registration number
        entry_time: Entry timestamp
        method: Entry method (rfid, qr, manual, anpr)
    """

    member_id: Optional[UUID] = None
    vehicle_number: Optional[str] = None
    entry_time: datetime
    method: Optional[str] = None  # rfid, qr, manual, anpr


class GateEntryCreate(GateEntryBase):
    """Gate entry check-in schema."""
    pass


class GateCheckout(BaseModel):
    """Gate checkout schema."""

    exit_time: datetime


class GateEntryResponse(GateEntryBase):
    """Gate entry response schema."""

    id: int
    exit_time: Optional[datetime] = None
    is_inbound: bool
    created_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Patrol Log Schemas
# =========================================================================

class PatrolLogBase(BaseModel):
    """
    Base patrol log schema.

    Contains the common fields for patrol operations.

    Attributes:
        guard_id: Security guard user ID
        route_name: Patrol route name
        start_time: Patrol start time
        checkpoints: List of checkpoints visited
    """

    guard_id: Optional[UUID] = None
    route_name: Optional[str] = None
    start_time: datetime
    checkpoints: Optional[dict] = None


class PatrolLogCreate(PatrolLogBase):
    """Patrol log creation schema."""
    pass


class PatrolLogUpdate(BaseModel):
    """Patrol log update schema."""

    guard_id: Optional[UUID] = None
    route_name: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    checkpoints: Optional[dict] = None
    status: Optional[str] = None


class PatrolLogResponse(PatrolLogBase):
    """Patrol log response schema."""

    id: int
    end_time: Optional[datetime] = None
    status: str = "in_progress"
    created_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Visitor Log Schemas
# =========================================================================

class VisitorLogBase(BaseModel):
    """
    Base visitor log schema.

    Contains the common fields for visitor operations.

    Attributes:
        visitor_name: Visitor's full name
        visitor_phone: Visitor's phone number
        visitor_id_number: Visitor's ID number
        host_member_id: Member hosting the visitor
        vehicle_number: Visitor's vehicle number
        purpose: Visit purpose
    """

    visitor_name: str = Field(..., max_length=255)
    visitor_phone: Optional[str] = None
    visitor_id_number: Optional[str] = None
    host_member_id: Optional[UUID] = None
    vehicle_number: Optional[str] = None
    purpose: Optional[str] = None


class VisitorLogCreate(VisitorLogBase):
    """Visitor log check-in schema."""

    check_in: datetime = Field(default_factory=datetime.utcnow)


class VisitorLogUpdate(BaseModel):
    """Visitor log update schema."""

    visitor_name: Optional[str] = None
    visitor_phone: Optional[str] = None
    visitor_id_number: Optional[str] = None
    check_out: Optional[datetime] = None
    status: Optional[str] = None
    qr_code: Optional[str] = None


class VisitorLogResponse(VisitorLogBase):
    """Visitor log response schema."""

    id: int
    check_in: datetime
    check_out: Optional[datetime] = None
    status: str = "checked_in"
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True