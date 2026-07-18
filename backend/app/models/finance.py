"""Financial models for contributions, payments, and expenses."""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, Numeric, Date, DateTime, Boolean, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.property import Plot


class ContributionPlan(Base):
    """Contribution plan model."""

    __tablename__ = "contribution_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    contribution_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # first, second, monthly
    base_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    discount_rate: Mapped[Optional[float]] = mapped_column(Numeric(5, 4), default=0)
    penalty_rate: Mapped[Optional[float]] = mapped_column(Numeric(5, 4), default=0)
    penalty_cap: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    contributions: Mapped[list["Contribution"]] = relationship(
        back_populates="plan", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<ContributionPlan {self.name}>"


class Contribution(Base):
    """Contribution model."""

    __tablename__ = "contributions"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contribution_plans.id")
    )
    plot_id: Mapped[int] = mapped_column(ForeignKey("plots.id"))
    member_id: Mapped[UUID] = mapped_column(ForeignKey("members.id"))
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount_due: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    penalty_applied: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    carry_forward: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # pending, paid, overdue, cancelled
    reference_number: Mapped[Optional[str]] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    plan: Mapped[Optional["ContributionPlan"]] = relationship(
        back_populates="contributions", lazy="selectin"
    )
    plot: Mapped["Plot"] = relationship(back_populates="contributions", lazy="selectin")
    member: Mapped["Member"] = relationship(back_populates="contributions", lazy="selectin")
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="contribution", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Contribution {self.id}:{self.status}>"


class Payment(Base):
    """Payment model."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[UUID] = mapped_column(ForeignKey("members.id"))
    contribution_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contributions.id")
    )
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    payment_method: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # mpesa, bank, cash, quickbooks
    reference: Mapped[Optional[str]] = mapped_column(String(100))
    mpesa_transaction_id: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(
        String(20), default="completed"
    )  # pending, completed, failed, refunded
    receipt_url: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    member: Mapped["Member"] = relationship(back_populates="payments", lazy="selectin")
    contribution: Mapped[Optional["Contribution"]] = relationship(
        back_populates="payments", lazy="selectin"
    )
    mpesa_transaction: Mapped[Optional["MPESTATransaction"]] = relationship(
        back_populates="payment", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Payment {self.id}:{self.amount}>"


class MPESTATransaction(Base):
    """M-PESA transaction model."""

    __tablename__ = "mpesa_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    transaction_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    payment_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("payments.id")
    )
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # pending, completed, failed
    merchant_request_id: Mapped[Optional[str]] = mapped_column(String(100))
    checkout_request_id: Mapped[Optional[str]] = mapped_column(String(100))
    result_code: Mapped[Optional[int]] = mapped_column()
    result_description: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    payment: Mapped[Optional["Payment"]] = relationship(
        back_populates="mpesa_transaction", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<MPESTATransaction {self.transaction_id}>"


class ServiceChargePlan(Base):
    """Service charge plan model."""

    __tablename__ = "service_charge_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    base_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    rate_per_sq_m: Mapped[Optional[float]] = mapped_column(Numeric(10, 4), default=0)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    service_charges: Mapped[list["ServiceCharge"]] = relationship(
        back_populates="plan", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<ServiceChargePlan {self.name}>"


class ServiceCharge(Base):
    """Service charge model."""

    __tablename__ = "service_charges"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("service_charge_plans.id")
    )
    plot_id: Mapped[int] = mapped_column(ForeignKey("plots.id"))
    billing_period: Mapped[date] = mapped_column(Date, nullable=False)  # First day of the month
    amount_due: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    carry_forward: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # pending, paid, overdue
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    plan: Mapped[Optional["ServiceChargePlan"]] = relationship(
        back_populates="service_charges", lazy="selectin"
    )
    plot: Mapped["Plot"] = relationship(back_populates="service_charges", lazy="selectin")

    def __repr__(self) -> str:
        return f"<ServiceCharge {self.id}:{self.billing_period}>"


class ExpenseCategory(Base):
    """Expense category model."""

    __tablename__ = "expense_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    budgeted_amount: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    expenses: Mapped[list["Expense"]] = relationship(
        back_populates="category", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<ExpenseCategory {self.name}>"


class Expense(Base):
    """Expense model."""

    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("expense_categories.id")
    )
    vendor_name: Mapped[Optional[str]] = mapped_column(String(255))
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    receipt_url: Mapped[Optional[str]] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # pending, approved, paid
    approved_by: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    category: Mapped[Optional["ExpenseCategory"]] = relationship(
        back_populates="expenses", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Expense {self.id}:{self.amount}>"
