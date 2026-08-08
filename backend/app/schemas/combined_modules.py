"""
Schemas for Maintenance, Visitor, Communications, Gate Control modules.
"""

from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


# ==================== MAINTENANCE SCHEMAS ====================

class MaintenanceRequestBase(BaseModel):
    issue_type: str
    description: str
    priority: str = "medium"
    location: str


class MaintenanceRequestCreate(MaintenanceRequestBase):
    pass


class MaintenanceRequestResponse(MaintenanceRequestBase):
    id: int
    status: str
    requested_by: Optional[UUID] = None
    requested_at: datetime
    completed_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MaintenanceWorkOrderCreate(BaseModel):
    request_id: int
    assigned_to: Optional[str] = None
    estimated_cost: Optional[Decimal] = None
    estimated_completion: Optional[datetime] = None


class MaintenanceWorkOrderResponse(BaseModel):
    id: int
    work_order_number: str
    request_id: int
    assigned_to: Optional[str] = None
    estimated_cost: Optional[Decimal] = None
    actual_cost: Optional[Decimal] = None
    status: str
    start_date: Optional[datetime] = None
    completion_date: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MaintenanceAssetCreate(BaseModel):
    asset_type: str
    name: str
    location: str
    purchase_date: Optional[datetime] = None
    warranty_end: Optional[datetime] = None
    maintenance_interval_days: Optional[int] = None


class MaintenanceAssetResponse(MaintenanceAssetCreate):
    id: int
    status: str
    last_maintained: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================== VISITOR SCHEMAS ====================

class VisitorRegistrationCreate(BaseModel):
    visitor_name: str
    visitor_phone: Optional[str] = None
    visitor_id_type: Optional[str] = None
    visitor_id_number: Optional[str] = None
    purpose: str
    expected_check_in: datetime
    expected_check_out: Optional[datetime] = None


class VisitorRegistrationResponse(VisitorRegistrationCreate):
    id: int
    host_member_id: UUID
    status: str
    registered_by: Optional[UUID] = None
    registered_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VisitorCheckInOut(BaseModel):
    check_in_at: Optional[datetime] = None
    check_out_at: Optional[datetime] = None
    notes: Optional[str] = None


class VisitorLogResponse(BaseModel):
    id: int
    registration_id: int
    check_in_at: Optional[datetime] = None
    check_out_at: Optional[datetime] = None
    checked_in_by: Optional[UUID] = None
    checked_out_by: Optional[UUID] = None
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================== COMMUNICATIONS SCHEMAS ====================

class CommunicationsMessageCreate(BaseModel):
    recipient_id: UUID
    message_type: str
    channel: str
    subject: Optional[str] = None
    content: str


class CommunicationsMessageResponse(CommunicationsMessageCreate):
    id: int
    sender_id: UUID
    status: str
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    retry_count: int = 0
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommunicationsTemplateCreate(BaseModel):
    name: str
    template_type: str
    channel: str
    subject: Optional[str] = None
    content: str


class CommunicationsTemplateResponse(CommunicationsTemplateCreate):
    id: int
    created_by: Optional[UUID] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommunicationsBulkSend(BaseModel):
    recipient_ids: List[str]
    template_id: Optional[int] = None
    message_type: str
    channel: str
    subject: Optional[str] = None
    content: Optional[str] = None


# ==================== GATE CONTROL SCHEMAS ====================

class GateAccessCreate(BaseModel):
    access_type: str
    member_id: Optional[UUID] = None
    visitor_id: Optional[int] = None
    vehicle_plate: Optional[str] = None
    access_level: str = "standard"
    expires_at: Optional[datetime] = None
    reason: Optional[str] = None


class GateAccessResponse(GateAccessCreate):
    id: int
    is_active: bool
    granted_by: Optional[UUID] = None
    granted_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GateAccessValidation(BaseModel):
    access_id: int
    accessed_at: datetime = Field(default_factory=datetime.utcnow)


class GateAccessLogResponse(BaseModel):
    id: int
    access_id: int
    access_granted: bool
    reason_denied: Optional[str] = None
    accessed_at: datetime

    model_config = ConfigDict(from_attributes=True)
