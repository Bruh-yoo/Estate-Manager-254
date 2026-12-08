"""
Maintenance domain models - Work orders, requests, assets, vendors.

Domain: Maintenance/Operations
Tables:
  - maintenance_requests: Maintenance requests from members
  - maintenance_work_orders: Work order tracking
  - maintenance_assets: Asset tracking and history
  - maintenance_vendors: Vendor information
"""

from datetime import datetime
from typing import Optional, TYPE_CHECKING
from uuid import UUID
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, String, Text, Boolean, func, Index, Date, Numeric, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.property import Plot


class MaintenanceRequest(Base):
    """Maintenance request from member."""

    __tablename__ = "maintenance_requests"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    issue_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # plumbing, electrical, painting, etc.

    @property
    def category(self):
        return self.issue_type

    @category.setter
    def category(self, value):
        self.issue_type = value

    description: Mapped[str] = mapped_column(Text, nullable=False)

    priority: Mapped[str] = mapped_column(
        String(20), default="medium", index=True
    )  # critical, high, medium, low

    status: Mapped[str] = mapped_column(
        String(20), default="open", index=True
    )  # open, assigned, in_progress, completed, closed

    plot_id: Mapped[int] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE"), nullable=False, index=True
    )

    member_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("members.id", ondelete="SET NULL"), nullable=True, index=True
    )

    requested_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completion_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    work_orders: Mapped[list["MaintenanceWorkOrder"]] = relationship(
        "MaintenanceWorkOrder", back_populates="request", cascade="all, delete-orphan"
    )

    plot: Mapped["Plot"] = relationship(
        "Plot", back_populates="maintenance_requests", lazy="selectin"
    )

    member: Mapped[Optional["Member"]] = relationship(
        "Member", back_populates="maintenance_requests", lazy="selectin"
    )

    __table_args__ = (
        Index("idx_request_priority_status", "priority", "status"),
    )

    def __repr__(self) -> str:
        return f"<MaintenanceRequest {self.id}: {self.issue_type} ({self.priority})>"


class MaintenanceWorkOrder(Base):
    """Work order for maintenance request."""

    __tablename__ = "maintenance_work_orders"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    request_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("maintenance_requests.id", ondelete="CASCADE"), nullable=True, index=True
    )
    plot_id: Mapped[int] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vendor_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("maintenance_vendors.id", ondelete="SET NULL"), nullable=True, index=True
    )

    work_order_number: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True, unique=True
    )

    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(20), default="medium")

    assigned_to: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Vendor name

    estimated_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    actual_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)

    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completion_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)
    estimated_completion: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)

    status: Mapped[str] = mapped_column(
        String(20), default="pending", index=True
    )  # pending, in_progress, completed, on_hold

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    request: Mapped[MaintenanceRequest] = relationship(
        "MaintenanceRequest", back_populates="work_orders"
    )
    plot: Mapped["Plot"] = relationship(
        "Plot", back_populates="work_orders", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<MaintenanceWorkOrder {self.work_order_number}>"


class MaintenanceAsset(Base):
    """Tracked maintenance asset."""

    __tablename__ = "maintenance_assets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    plot_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE"), nullable=True, index=True
    )

    asset_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    serial_number: Mapped[Optional[str]] = mapped_column(String(100))
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    purchase_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)
    warranty_end: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)

    last_maintained: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)
    maintenance_interval_days: Mapped[Optional[int]] = mapped_column(nullable=True)

    status: Mapped[str] = mapped_column(
        String(20), default="active", index=True
    )  # active, inactive, maintenance_needed

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    plot: Mapped["Plot"] = relationship(
        "Plot", back_populates="assets", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<MaintenanceAsset {self.name}>"


class Vendor(Base):
    """Vendor for maintenance services."""

    __tablename__ = "maintenance_vendors"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    services: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 2), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<Vendor {self.name}>"


# Aliases for backward compatibility with endpoints
WorkOrder = MaintenanceWorkOrder
Asset = MaintenanceAsset
