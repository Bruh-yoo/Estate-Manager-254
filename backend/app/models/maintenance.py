"""Maintenance models for work orders and assets."""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, DateTime, Date, Integer, Boolean, Numeric, Text, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.property import Plot


class MaintenanceRequest(Base):
    """
    Maintenance request model.

    Represents a maintenance request submitted by a member or tenant.
    Can be converted to a work order for tracking.

    Attributes:
        id: Integer primary key
        plot_id: Foreign key to plots table
        member_id: Foreign key to members table (who submitted)
        category: Request category (plumbing, electrical, hvac, etc.)
        priority: Priority level (low, medium, high, urgent)
        title: Brief title of the request
        description: Detailed description
        status: Current status (submitted, acknowledged, scheduled, completed, rejected)
        scheduled_at: When work is scheduled
        completed_at: When work was completed
        cost: Total cost of maintenance
        vendor_id: Foreign key to vendors table
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        plot: The associated Plot
        member: The associated Member
    """

    __tablename__ = "maintenance_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    plot_id: Mapped[int] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE")
    )
    member_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE")
    )

    category: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # plumbing, electrical, hvac, landscaping, security, painting, cleaning, other

    priority: Mapped[str] = mapped_column(
        String(20), default="medium"
    )  # low, medium, high, urgent

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)

    status: Mapped[str] = mapped_column(
        String(20), default="submitted"
    )  # submitted, acknowledged, scheduled, in_progress, completed, rejected

    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    cost: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    vendor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("vendors.id"))

    # Photo URLs for documentation
    photo_urls: Mapped[Optional[list]] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    plot: Mapped["Plot"] = relationship(back_populates="maintenance_requests", lazy="selectin")
    member: Mapped["Member"] = relationship(back_populates="maintenance_requests", lazy="selectin")
    vendor: Mapped[Optional["Vendor"]] = relationship(back_populates="requests", lazy="selectin")
    work_order: Mapped[Optional["WorkOrder"]] = relationship(back_populates="request", lazy="selectin")

    def __repr__(self) -> str:
        return f"<MaintenanceRequest {self.id}:{self.title}>"


class WorkOrder(Base):
    """
    Work order model.

    Represents an official work order generated from a maintenance request
    or independently. Tracks the work execution.

    Attributes:
        id: Integer primary key
        request_id: Optional foreign key to maintenance_requests
        plot_id: Foreign key to plots table
        vendor_id: Foreign key to vendors table
        title: Work order title
        description: Work order description
        status: Work order status (pending, in_progress, completed, closed, cancelled)
        priority: Priority level
        assigned_at: When work was assigned
        started_at: When work started
        completed_at: When work was completed
        cost: Total cost
        created_at: Record creation timestamp
        plot: The associated Plot
        vendor: The associated Vendor
        request: The source MaintenanceRequest (if any)
    """

    __tablename__ = "work_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("maintenance_requests.id")
    )
    plot_id: Mapped[int] = mapped_column(ForeignKey("plots.id", ondelete="CASCADE"))
    vendor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("vendors.id"))

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)

    status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # pending, in_progress, completed, closed, cancelled

    priority: Mapped[str] = mapped_column(
        String(20), default="medium"
    )  # low, medium, high, urgent

    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    cost: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    request: Mapped[Optional["MaintenanceRequest"]] = relationship(
        back_populates="work_order", lazy="selectin"
    )
    plot: Mapped["Plot"] = relationship(back_populates="work_orders", lazy="selectin")
    vendor: Mapped[Optional["Vendor"]] = relationship(back_populates="work_orders", lazy="selectin")

    def __repr__(self) -> str:
        return f"<WorkOrder {self.id}:{self.title}>"


class Vendor(Base):
    """
    Vendor/contractor model.

    Represents contractors and vendors who provide maintenance services.

    Attributes:
        id: Integer primary key
        name: Vendor name
        contact_person: Contact person name
        phone: Contact phone number
        email: Contact email
        services: Types of services offered
        is_active: Whether vendor is active
        rating: Average rating (1-5)
        created_at: Record creation timestamp
        requests: Maintenance requests assigned to this vendor
        work_orders: Work orders assigned to this vendor
    """

    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    email: Mapped[Optional[str]] = mapped_column(String(255))

    services: Mapped[Optional[list]] = mapped_column(JSON)  # List of service types
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    rating: Mapped[Optional[float]] = mapped_column(Numeric(3, 2))  # 1-5 scale

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    requests: Mapped[list["MaintenanceRequest"]] = relationship(
        back_populates="vendor", lazy="selectin"
    )
    work_orders: Mapped[list["WorkOrder"]] = relationship(
        back_populates="vendor", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Vendor {self.name}>"


class Asset(Base):
    """
    Asset model.

    Represents property assets that require maintenance (elevators, pumps, gates, etc.).

    Attributes:
        id: Integer primary key
        plot_id: Optional foreign key to plots table
        name: Asset name
        asset_type: Type of asset
        serial_number: Manufacturer serial number
        purchase_date: When asset was purchased
        warranty_end: Warranty expiration date
        last_service: When last serviced
        next_service: When next service is due
        status: Asset status (active, maintenance, retired)
        created_at: Record creation timestamp
    """

    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    plot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("plots.id"))

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # elevator, pump, generator, gate, pool, other
    serial_number: Mapped[Optional[str]] = mapped_column(String(100))

    purchase_date: Mapped[Optional[date]] = mapped_column(Date)
    warranty_end: Mapped[Optional[date]] = mapped_column(Date)
    last_service: Mapped[Optional[date]] = mapped_column(Date)
    next_service: Mapped[Optional[date]] = mapped_column(Date)

    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )  # active, maintenance, retired

    notes: Mapped[Optional[str]] = mapped_column(Text)
    maintenance_history: Mapped[Optional[list]] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    plot: Mapped[Optional["Plot"]] = relationship(back_populates="assets", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Asset {self.name}:{self.asset_type}>"