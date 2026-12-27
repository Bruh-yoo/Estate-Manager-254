"""
Maintenance schemas.

This module defines Pydantic models for maintenance requests and work orders.
Pydantic provides automatic validation and serialization for API data.

The schemas cover:
- Maintenance requests
- Work orders
- Vendors
- Assets
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# =========================================================================
# Maintenance Request Schemas
# =========================================================================


class MaintenanceRequestBase(BaseModel):
    """
    Base maintenance request schema.

    Contains the common fields for maintenance request operations.

    Attributes:
        plot_id: Foreign key to plots table
        member_id: Foreign key to members table
        category: Request category
        priority: Priority level
        title: Brief title of request
        description: Detailed description
    """

    plot_id: int
    member_id: UUID | None = None
    estate_id: int | None = None
    category: str = Field(..., max_length=50)  # plumbing, electrical, hvac, etc.
    priority: str | None = "medium"  # low, medium, high, urgent
    title: str = Field(..., max_length=255)
    description: str | None = None


class MaintenanceRequestCreate(MaintenanceRequestBase):
    """Maintenance request creation schema."""


class MaintenanceRequestUpdate(BaseModel):
    """Maintenance request update schema."""

    plot_id: int | None = None
    member_id: UUID | None = None
    estate_id: int | None = None
    category: str | None = None
    priority: str | None = None
    title: str | None = None
    description: str | None = None
    status: str | None = None
    scheduled_at: datetime | None = None
    completed_at: datetime | None = None
    photo_urls: list | None = None


class MaintenanceRequestResponse(MaintenanceRequestBase):
    """Maintenance request response schema."""

    id: int
    status: str = "submitted"
    scheduled_at: datetime | None = None
    completed_at: datetime | None = None
    cost: float | None = None
    vendor_id: int | None = None
    photo_urls: list | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Work Order Schemas
# =========================================================================


class WorkOrderBase(BaseModel):
    """
    Base work order schema.

    Contains the common fields for work order operations.

    Attributes:
        request_id: Optional foreign key to maintenance_requests
        plot_id: Foreign key to plots table
        vendor_id: Foreign key to vendors table
        title: Work order title
        description: Work order description
        priority: Priority level
    """

    request_id: int | None = None
    plot_id: int
    vendor_id: int | None = None
    title: str = Field(..., max_length=255)
    description: str | None = None
    priority: str | None = "medium"


class WorkOrderCreate(WorkOrderBase):
    """Work order creation schema."""


class WorkOrderUpdate(BaseModel):
    """Work order update schema."""

    plot_id: int | None = None
    vendor_id: int | None = None
    title: str | None = None
    description: str | None = None
    priority: str | None = None
    status: str | None = None
    assigned_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    cost: float | None = None


class WorkOrderResponse(WorkOrderBase):
    """Work order response schema."""

    id: int
    status: str = "pending"
    assigned_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    cost: float | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Vendor Schemas
# =========================================================================


class VendorBase(BaseModel):
    """
    Base vendor schema.

    Contains the common fields for vendor operations.

    Attributes:
        name: Vendor name
        contact_person: Contact person name
        phone: Contact phone
        email: Contact email
        services: Types of services offered
    """

    name: str = Field(..., max_length=255)
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
    services: list | None = None


class VendorCreate(VendorBase):
    """Vendor creation schema."""


class VendorUpdate(BaseModel):
    """Vendor update schema."""

    name: str | None = None
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
    services: list | None = None
    is_active: bool | None = None
    rating: float | None = None


class VendorResponse(VendorBase):
    """Vendor response schema."""

    id: int
    is_active: bool = True
    rating: float | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Asset Schemas
# =========================================================================


class AssetBase(BaseModel):
    """
    Base asset schema.

    Contains the common fields for asset operations.

    Attributes:
        plot_id: Optional foreign key to plots table
        name: Asset name
        asset_type: Type of asset
        serial_number: Serial number
        purchase_date: Purchase date
        warranty_end: Warranty expiration
    """

    plot_id: int | None = None
    name: str = Field(..., max_length=255)
    asset_type: str = Field(..., max_length=50)  # elevator, pump, etc.
    serial_number: str | None = None
    purchase_date: date | None = None
    warranty_end: date | None = None


class AssetCreate(AssetBase):
    """Asset creation schema."""


class AssetUpdate(BaseModel):
    """Asset update schema."""

    plot_id: int | None = None
    name: str | None = None
    asset_type: str | None = None
    serial_number: str | None = None
    purchase_date: date | None = None
    warranty_end: date | None = None
    last_service: date | None = None
    next_service: date | None = None
    status: str | None = None
    notes: str | None = None


class AssetResponse(AssetBase):
    """Asset response schema."""

    id: int
    last_service: date | None = None
    next_service: date | None = None
    status: str = "active"
    maintenance_history: list | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
