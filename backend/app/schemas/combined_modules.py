"""
Schemas for Maintenance, Visitor, Communications, Gate Control modules.
"""

from datetime import datetime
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
    requested_by: UUID | None = None
    requested_at: datetime
    completed_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MaintenanceWorkOrderCreate(BaseModel):
    request_id: int
    assigned_to: str | None = None
    estimated_cost: Decimal | None = None
    estimated_completion: datetime | None = None


class MaintenanceWorkOrderResponse(BaseModel):
    id: int
    work_order_number: str
    request_id: int
    assigned_to: str | None = None
    estimated_cost: Decimal | None = None
    actual_cost: Decimal | None = None
    status: str
    start_date: datetime | None = None
    completion_date: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class MaintenanceAssetCreate(BaseModel):
    asset_type: str
    name: str
    location: str
    purchase_date: datetime | None = None
    warranty_end: datetime | None = None
    maintenance_interval_days: int | None = None


class MaintenanceAssetResponse(MaintenanceAssetCreate):
    id: int
    status: str
    last_maintained: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================== VISITOR SCHEMAS ====================


class VisitorRegistrationCreate(BaseModel):
    visitor_name: str
    visitor_phone: str | None = None
    visitor_id_type: str | None = None
    visitor_id_number: str | None = None
    purpose: str
    expected_check_in: datetime
    expected_check_out: datetime | None = None


class VisitorRegistrationResponse(VisitorRegistrationCreate):
    id: int
    host_member_id: UUID
    status: str
    registered_by: UUID | None = None
    registered_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VisitorCheckInOut(BaseModel):
    check_in_at: datetime | None = None
    check_out_at: datetime | None = None
    notes: str | None = None


class VisitorLogResponse(BaseModel):
    id: int
    registration_id: int
    check_in_at: datetime | None = None
    check_out_at: datetime | None = None
    checked_in_by: UUID | None = None
    checked_out_by: UUID | None = None
    notes: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================== COMMUNICATIONS SCHEMAS ====================


class CommunicationsMessageCreate(BaseModel):
    recipient_id: UUID
    message_type: str
    channel: str
    subject: str | None = None
    content: str


class CommunicationsMessageResponse(CommunicationsMessageCreate):
    id: int
    sender_id: UUID
    status: str
    sent_at: datetime | None = None
    delivered_at: datetime | None = None
    read_at: datetime | None = None
    retry_count: int = 0
    error_message: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommunicationsTemplateCreate(BaseModel):
    name: str
    template_type: str
    channel: str
    subject: str | None = None
    content: str


class CommunicationsTemplateResponse(CommunicationsTemplateCreate):
    id: int
    created_by: UUID | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommunicationsBulkSend(BaseModel):
    recipient_ids: list[str]
    template_id: int | None = None
    message_type: str
    channel: str
    subject: str | None = None
    content: str | None = None


# ==================== GATE CONTROL SCHEMAS ====================


class GateAccessCreate(BaseModel):
    access_type: str
    member_id: UUID | None = None
    visitor_id: int | None = None
    vehicle_plate: str | None = None
    access_level: str = "standard"
    expires_at: datetime | None = None
    reason: str | None = None


class GateAccessResponse(GateAccessCreate):
    id: int
    is_active: bool
    granted_by: UUID | None = None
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
    reason_denied: str | None = None
    accessed_at: datetime

    model_config = ConfigDict(from_attributes=True)
