"""Property models for plots and ownership."""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, Numeric, JSON, Date, DateTime, Boolean, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.finance import Contribution, ServiceCharge


class Plot(Base):
    """Plot/property model."""

    __tablename__ = "plots"

    id: Mapped[int] = mapped_column(primary_key=True)
    plot_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    block: Mapped[Optional[str]] = mapped_column(String(50))
    size_sq_m: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    size_sq_f: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # residential, commercial
    type: Mapped[Optional[str]] = mapped_column(String(50))  # detached, semi-detached, apartment
    status: Mapped[str] = mapped_column(
        String(50), default="available"
    )  # available, occupied, maintenance
    coordinates: Mapped[Optional[dict]] = mapped_column(JSON)  # GPS coordinates
    amenities: Mapped[Optional[list]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    owners: Mapped[list["PlotOwner"]] = relationship(
        back_populates="plot", lazy="selectin"
    )
    tenants: Mapped[list["Tenant"]] = relationship(back_populates="plot", lazy="selectin")
    contributions: Mapped[list["Contribution"]] = relationship(
        back_populates="plot", lazy="selectin"
    )
    service_charges: Mapped[list["ServiceCharge"]] = relationship(
        back_populates="plot", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Plot {self.plot_number}>"


class PlotOwner(Base):
    """Plot owner association model."""

    __tablename__ = "plot_owners"

    plot_id: Mapped[int] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE"), primary_key=True
    )
    member_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE"), primary_key=True
    )
    ownership_type: Mapped[str] = mapped_column(
        String(50), default="owner"
    )  # owner, tenant, agent
    share_percentage: Mapped[float] = mapped_column(Numeric(5, 2), default=100.00)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    plot: Mapped["Plot"] = relationship(back_populates="owners", lazy="selectin")
    member: Mapped["Member"] = relationship(back_populates="plot_ownerships", lazy="selectin")

    def __repr__(self) -> str:
        return f"<PlotOwner {self.plot_id}:{self.member_id}>"


class Tenant(Base):
    """Tenant model for rental properties."""

    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[UUID] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE")
    )
    plot_id: Mapped[int] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE")
    )
    lease_start: Mapped[date] = mapped_column(Date, nullable=False)
    lease_end: Mapped[Optional[date]] = mapped_column(Date)
    rent_amount: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    deposit_amount: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )  # active, inactive, ended
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    member: Mapped["Member"] = relationship(back_populates="tenants", lazy="selectin")
    plot: Mapped["Plot"] = relationship(back_populates="tenants", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Tenant {self.member_id}:{self.plot_id}>"
