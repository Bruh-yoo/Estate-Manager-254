"""Maintenance models for work orders, vendors, and assets.

This module defines the SQLAlchemy ORM models for:
- MaintenanceRequest: Member maintenance requests
- WorkOrder: Work orders assigned to vendors
- Vendor: Service providers
- Asset: Property assets requiring maintenance
"""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, DateTime, Date, Numeric, Boolean, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.property import Plot


class MaintenanceRequest(Base):
    """Maintenance request model."""

    __tablename__ = "maintenance_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("members.id"))
    plot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("plots.id"))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1000))
    category: Mapped[Optional[str]] = mapped_column(String(50))
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    scheduled_date: Mapped[Optional[date]] = mapped_column(Date)
    completed_date: Mapped[Optional[date]] = mapped_column(Date)
    estimated_cost: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    actual_cost: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    assigned_to: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id"))
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    member: Mapped[Optional["Member"]] = relationship(back_populates="maintenance_requests", lazy="selectin")
    plot: Mapped[Optional["Plot"]] = relationship(back_populates="maintenance_requests", lazy="selectin")

    def __repr__(self) -> str:
        return f"<MaintenanceRequest {self.id}:{self.title}>"


class WorkOrder(Base):
    """Work order model."""

    __tablename__ = "work_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    maintenance_request_id: Mapped[int] = mapped_column(ForeignKey("maintenance_requests.id"))
    vendor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("vendors.id"))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(20), default="draft")
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    scheduled_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    scheduled_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    actual_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    actual_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    labor_cost: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    material_cost: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    total_cost: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    vendor: Mapped[Optional["Vendor"]] = relationship(back_populates="work_orders", lazy="selectin")

    def __repr__(self) -> str:
        return f"<WorkOrder {self.id}:{self.title}>"


class Vendor(Base):
    """Vendor model."""

    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    email: Mapped[Optional[str]] = mapped_column(String(255))
    address: Mapped[Optional[str]] = mapped_column(String(500))
    services: Mapped[Optional[list]] = mapped_column(JSON)
    rating: Mapped[float] = mapped_column(Numeric(3, 2), default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    work_orders: Mapped[list["WorkOrder"]] = relationship(back_populates="vendor", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Vendor {self.name}>"


class Asset(Base):
    """Asset model for property equipment."""

    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    plot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("plots.id"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    serial_number: Mapped[Optional[str]] = mapped_column(String(100))
    purchase_date: Mapped[Optional[date]] = mapped_column(Date)
    warranty_expiry: Mapped[Optional[date]] = mapped_column(Date)
    last_maintenance: Mapped[Optional[date]] = mapped_column(Date)
    next_maintenance: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="active")
    notes: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    plot: Mapped[Optional["Plot"]] = relationship(back_populates="assets", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Asset {self.name}>"