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

from datetime import datetime, date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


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
    member_id: Optional[UUID] = None
    category: str = Field(..., max_length=50)  # plumbing, electrical, hvac, etc.
    priority: Optional[str] = "medium"  # low, medium, high, urgent
    title: str = Field(..., max_length=255)
    description: Optional[str] = None


class MaintenanceRequestCreate(MaintenanceRequestBase):
    """Maintenance request creation schema."""
    pass


class MaintenanceRequestUpdate(BaseModel):
    """Maintenance request update schema."""

    plot_id: Optional[int] = None
    member_id: Optional[UUID] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    photo_urls: Optional[list] = None


class MaintenanceRequestResponse(MaintenanceRequestBase):
    """Maintenance request response schema."""

    id: int
    status: str = "submitted"
    scheduled_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cost: Optional[float] = None
    vendor_id: Optional[int] = None
    photo_urls: Optional[list] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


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

    request_id: Optional[int] = None
    plot_id: int
    vendor_id: Optional[int] = None
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    priority: Optional[str] = "medium"


class WorkOrderCreate(WorkOrderBase):
    """Work order creation schema."""
    pass


class WorkOrderUpdate(BaseModel):
    """Work order update schema."""

    plot_id: Optional[int] = None
    vendor_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    assigned_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cost: Optional[float] = None


class WorkOrderResponse(WorkOrderBase):
    """Work order response schema."""

    id: int
    status: str = "pending"
    assigned_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cost: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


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
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    services: Optional[list] = None


class VendorCreate(VendorBase):
    """Vendor creation schema."""
    pass


class VendorUpdate(BaseModel):
    """Vendor update schema."""

    name: Optional[str] = None
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    services: Optional[list] = None
    is_active: Optional[bool] = None
    rating: Optional[float] = None


class VendorResponse(VendorBase):
    """Vendor response schema."""

    id: int
    is_active: bool = True
    rating: Optional[float] = None
    created_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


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

    plot_id: Optional[int] = None
    name: str = Field(..., max_length=255)
    asset_type: str = Field(..., max_length=50)  # elevator, pump, etc.
    serial_number: Optional[str] = None
    purchase_date: Optional[date] = None
    warranty_end: Optional[date] = None


class AssetCreate(AssetBase):
    """Asset creation schema."""
    pass


class AssetUpdate(BaseModel):
    """Asset update schema."""

    plot_id: Optional[int] = None
    name: Optional[str] = None
    asset_type: Optional[str] = None
    serial_number: Optional[str] = None
    purchase_date: Optional[date] = None
    warranty_end: Optional[date] = None
    last_service: Optional[date] = None
    next_service: Optional[date] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class AssetResponse(AssetBase):
    """Asset response schema."""

    id: int
    last_service: Optional[date] = None
    next_service: Optional[date] = None
    status: str = "active"
    maintenance_history: Optional[list] = None
    created_at: datetime

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True