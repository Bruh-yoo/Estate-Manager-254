"""
Property models for plots and ownership.

This module defines the property-related models:
- Zone: Estate zone/area classification
- Plot: Represents a property/plot in the estate
- PlotOwner: Association table linking members to plots (ownership)
- Tenant: Represents a tenant renting a property

The property system supports:
- Multiple ownership (joint ownership)
- Tenant management
- Property categorization (residential, commercial)
- Property types (detached, semi-detached, apartment)
- Zone-based plot organization
"""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING, List
from uuid import UUID

from sqlalchemy import String, Numeric, JSON, Date, DateTime, Boolean, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

# TYPE_CHECKING imports prevent circular dependencies in static analysis
if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.finance import Contribution, ServiceCharge
    from app.models.maintenance import MaintenanceWorkOrder, MaintenanceAsset, MaintenanceRequest


class Plot(Base):
    """
    Plot/property model.

    Represents a property in the estate. Each plot has a unique
    plot number and can be owned by multiple members (joint ownership).

    Attributes:
        id: Integer primary key
        plot_number: Unique estate-issued plot number
        block: Block or area identifier
        size_sq_m: Size in square meters
        size_sq_f: Size in square feet
        category: Property category (residential, commercial)
        type: Property type (detached, semi-detached, apartment)
        status: Property status (available, occupied, maintenance)
        coordinates: GPS coordinates as JSON
        amenities: List of amenities as JSON
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        owners: List of ownership records
        tenants: List of tenant records
        contributions: Contributions for this plot
        service_charges: Service charges for this plot
    """

    __tablename__ = "plots"

    id: Mapped[int] = mapped_column(primary_key=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Unique plot number assigned by the estate
    plot_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    # Location and size
    block: Mapped[Optional[str]] = mapped_column(String(50))
    size_sq_m: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    size_sq_f: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))

    # Property classification
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )  # residential, commercial

    type: Mapped[Optional[str]] = mapped_column(String(50))
    # detached, semi-detached, apartment

    # Status: available, occupied, maintenance
    status: Mapped[str] = mapped_column(
        String(50),
        default="available"
    )

    # Zone association
    zone_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("zones.id", ondelete="SET NULL")
    )

    # JSON fields for flexible data
    coordinates: Mapped[Optional[dict]] = mapped_column(JSON)
    # {"lat": float, "lng": float}

    amenities: Mapped[Optional[list]] = mapped_column(JSON)
    # ["pool", "gym", "garden"]

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    # Relationships
    owners: Mapped[list["PlotOwner"]] = relationship(
        back_populates="plot",
        lazy="selectin"
    )
    tenants: Mapped[list["Tenant"]] = relationship(
        back_populates="plot",
        lazy="selectin"
    )
    contributions: Mapped[list["Contribution"]] = relationship(
        back_populates="plot",
        lazy="selectin"
    )
    service_charges: Mapped[list["ServiceCharge"]] = relationship(
        back_populates="plot",
        lazy="selectin"
    )
    zone: Mapped[Optional["Zone"]] = relationship(
        "Zone",
        back_populates="plots",
        lazy="selectin"
    )
    # Maintenance ORM schema may differ from legacy migrations; load explicitly when needed.
    maintenance_requests: Mapped[list["MaintenanceRequest"]] = relationship(
        "MaintenanceRequest",
        back_populates="plot",
        lazy="noload",
    )
    work_orders: Mapped[list["MaintenanceWorkOrder"]] = relationship(
        "MaintenanceWorkOrder",
        back_populates="plot",
        lazy="noload",
    )
    assets: Mapped[list["MaintenanceAsset"]] = relationship(
        "MaintenanceAsset",
        back_populates="plot",
        lazy="noload",
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Plot {self.plot_number}>"


class PlotOwner(Base):
    """
    Plot owner association model.

    This is a many-to-many relationship table linking plots to members.
    It supports:
    - Joint ownership (multiple members per plot)
    - Share percentages for each owner
    - Ownership type (owner, tenant, agent)
    - Date ranges for ownership

    Attributes:
        plot_id: Foreign key to plots table
        member_id: Foreign key to members table
        ownership_type: Type of ownership (owner, tenant, agent)
        share_percentage: Percentage of ownership (default 100%)
        is_primary: Whether this is the primary owner
        start_date: When ownership began
        end_date: When ownership ended (if applicable)
        created_at: Record creation timestamp
        plot: The associated Plot
        member: The associated Member
    """

    __tablename__ = "plot_owners"

    # Composite primary key
    plot_id: Mapped[int] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE"),
        primary_key=True
    )
    member_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE"),
        primary_key=True
    )

    # Ownership details
    ownership_type: Mapped[str] = mapped_column(
        String(50),
        default="owner"
    )  # owner, tenant, agent

    share_percentage: Mapped[float] = mapped_column(
        Numeric(5, 2),
        default=100.00
    )

    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)

    # Date range
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    # Relationships
    plot: Mapped["Plot"] = relationship(back_populates="owners", lazy="selectin")
    member: Mapped["Member"] = relationship(
        back_populates="plot_ownerships",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<PlotOwner {self.plot_id}:{self.member_id}>"


class Tenant(Base):
    """
    Tenant model for rental properties.

    Represents a person renting a property. A tenant is a member
    who has a lease agreement for a specific plot.

    Attributes:
        id: Integer primary key
        member_id: Foreign key to members table
        plot_id: Foreign key to plots table
        lease_start: Lease agreement start date
        lease_end: Lease agreement end date (optional)
        rent_amount: Monthly rent amount
        deposit_amount: Security deposit amount
        status: Tenant status (active, inactive, ended)
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        member: The associated Member
        plot: The associated Plot
    """

    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign keys
    member_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE")
    )
    plot_id: Mapped[int] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE")
    )

    # Lease details
    lease_start: Mapped[date] = mapped_column(Date, nullable=False)
    lease_end: Mapped[Optional[date]] = mapped_column(Date)

    # Financial details
    rent_amount: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    deposit_amount: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))

    # Status: active, inactive, ended
    status: Mapped[str] = mapped_column(
        String(20),
        default="active"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    # Relationships
    member: Mapped["Member"] = relationship(back_populates="tenants", lazy="selectin")
    plot: Mapped["Plot"] = relationship(back_populates="tenants", lazy="selectin")

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Tenant {self.member_id}:{self.plot_id}>"


class Zone(Base):
    """
    Zone model for estate area classification.

    Represents a zone/area within the estate. Based on Excel analysis,
    estates typically have 7 zones for organization and reporting.

    Attributes:
        id: Integer primary key
        name: Zone name (e.g., "Zone 1")
        code: Short zone code (e.g., "Z01")
        description: Zone description
        status: Active/inactive status
        created_at: Record creation timestamp
        plots: Plots in this zone
    """

    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    # Relationships
    plots: Mapped[List["Plot"]] = relationship(
        back_populates="zone",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Zone {self.code}: {self.name}>"
