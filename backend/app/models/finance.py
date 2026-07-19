"""
Financial models for contributions, payments, and expenses.

This module defines the financial models:
- ContributionPlan: Template for contribution types
- Contribution: Individual contribution records
- Payment: Payment records for contributions
- MPESTATransaction: M-PESA payment transaction records
- ServiceChargePlan: Template for service charge types
- ServiceCharge: Service charge billing records
- ExpenseCategory: Categories for expenses
- Expense: Individual expense records

The financial system supports:
- Multiple contribution types (first, second, monthly)
- M-PESA mobile payment integration
- Service charge calculation based on property size
- Expense tracking and categorization
- Penalty calculation for overdue payments
"""

from datetime import datetime, date
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import String, Numeric, Date, DateTime, Boolean, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

# TYPE_CHECKING imports prevent circular dependencies
if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.property import Plot


class ContributionPlan(Base):
    """
    Contribution plan model.
    
    Defines templates for different types of contributions.
    Each plan specifies the amount, type, and penalty rules.
    
    Types:
    - first: Initial contribution for new members
    - second: Additional contribution for special projects
    - monthly: Regular monthly contribution
    
    Attributes:
        id: Integer primary key
        name: Plan name
        description: Plan description
        contribution_type: Type of contribution
        base_amount: Base contribution amount
        discount_rate: Optional discount rate
        penalty_rate: Daily penalty rate for overdue payments
        penalty_cap: Maximum penalty amount
        is_active: Whether the plan is active
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        contributions: List of contributions using this plan
    """
    
    __tablename__ = "contribution_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    
    # Type: first, second, monthly
    contribution_type: Mapped[str] = mapped_column(
        String(50), 
        nullable=False
    )
    
    # Financial details
    base_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    discount_rate: Mapped[Optional[float]] = mapped_column(Numeric(5, 4), default=0)
    penalty_rate: Mapped[Optional[float]] = mapped_column(Numeric(5, 4), default=0)
    penalty_cap: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), default=0)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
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
    contributions: Mapped[list["Contribution"]] = relationship(
        back_populates="plan", 
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<ContributionPlan {self.name}>"


class Contribution(Base):
    """
    Contribution model.
    
    Represents a contribution that a member needs to pay.
    Contributions are created based on ContributionPlans and
    can have penalties applied for late payment.
    
    Status values:
    - pending: Not yet paid
    - paid: Fully paid
    - overdue: Past due date
    - cancelled: Cancelled
    
    Attributes:
        id: Integer primary key
        plan_id: Optional reference to contribution plan
        plot_id: Foreign key to plots table
        member_id: Foreign key to members table
        due_date: Date when contribution is due
        amount_due: Total amount due
        amount_paid: Amount already paid
        penalty_applied: Penalty amount added
        carry_forward: Amount carried forward to next period
        status: Current status
        reference_number: Optional reference number
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        plan: The associated ContributionPlan
        plot: The associated Plot
        member: The associated Member
        payments: List of payments for this contribution
    """
    
    __tablename__ = "contributions"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Optional plan reference
    plan_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contribution_plans.id")
    )
    
    # Required references
    plot_id: Mapped[int] = mapped_column(ForeignKey("plots.id"))
    member_id: Mapped[UUID] = mapped_column(ForeignKey("members.id"))
    
    # Financial details
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount_due: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    penalty_applied: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    carry_forward: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    
    # Status: pending, paid, overdue, cancelled
    status: Mapped[str] = mapped_column(
        String(20), 
        default="pending"
    )
    
    reference_number: Mapped[Optional[str]] = mapped_column(String(100))
    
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
    plan: Mapped[Optional["ContributionPlan"]] = relationship(
        back_populates="contributions", 
        lazy="selectin"
    )
    plot: Mapped["Plot"] = relationship(back_populates="contributions", lazy="selectin")
    member: Mapped["Member"] = relationship(back_populates="contributions", lazy="selectin")
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="contribution", 
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Contribution {self.id}:{self.status}>"


class Payment(Base):
    """
    Payment model.
    
    Represents a payment made by a member. Payments can be
    for contributions or general payments.
    
    Payment methods:
    - mpesa: M-PESA mobile money
    - bank: Bank transfer
    - cash: Cash payment
    - quickbooks: QuickBooks integration
    
    Status values:
    - pending: Payment initiated but not confirmed
    - completed: Payment confirmed
    - failed: Payment failed
    - refunded: Payment refunded
    
    Attributes:
        id: Integer primary key
        member_id: Foreign key to members table
        contribution_id: Optional reference to contribution
        amount: Payment amount
        payment_date: Date of payment
        payment_method: Method of payment
        reference: Payment reference number
        mpesa_transaction_id: M-PESA transaction ID
        status: Current status
        receipt_url: URL to payment receipt
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        member: The associated Member
        contribution: The associated Contribution
        mpesa_transaction: M-PESA transaction details
    """
    
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # References
    member_id: Mapped[UUID] = mapped_column(ForeignKey("members.id"))
    contribution_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contributions.id")
    )
    
    # Financial details
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    
    # Payment method: mpesa, bank, cash, quickbooks
    payment_method: Mapped[str] = mapped_column(String(50), nullable=False)
    
    reference: Mapped[Optional[str]] = mapped_column(String(100))
    mpesa_transaction_id: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Status: pending, completed, failed, refunded
    status: Mapped[str] = mapped_column(
        String(20), 
        default="completed"
    )
    
    receipt_url: Mapped[Optional[str]] = mapped_column(String(500))
    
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
    member: Mapped["Member"] = relationship(back_populates="payments", lazy="selectin")
    contribution: Mapped[Optional["Contribution"]] = relationship(
        back_populates="payments", 
        lazy="selectin"
    )
    mpesa_transaction: Mapped[Optional["MPESTATransaction"]] = relationship(
        back_populates="payment", 
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Payment {self.id}:{self.amount}>"


class MPESTATransaction(Base):
    """
    M-PESA transaction model.
    
    Records M-PESA payment transactions for tracking and reconciliation.
    M-PESA is Safaricom's mobile money service used widely in Kenya.
    
    Status values:
    - pending: Transaction initiated
    - completed: Transaction successful
    - failed: Transaction failed
    
    Attributes:
        id: Integer primary key
        transaction_id: Unique M-PESA transaction ID
        payment_id: Optional reference to payment
        amount: Transaction amount
        phone_number: Phone number used for payment
        status: Transaction status
        merchant_request_id: M-PESA merchant request ID
        checkout_request_id: M-PESA checkout request ID
        result_code: M-PESA result code
        result_description: M-PESA result description
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        payment: The associated Payment
    """
    
    __tablename__ = "mpesa_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Unique M-PESA transaction ID
    transaction_id: Mapped[str] = mapped_column(
        String(100), 
        unique=True, 
        nullable=False
    )
    
    payment_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("payments.id")
    )
    
    # Transaction details
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # Status: pending, completed, failed
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # M-PESA specific fields
    merchant_request_id: Mapped[Optional[str]] = mapped_column(String(100))
    checkout_request_id: Mapped[Optional[str]] = mapped_column(String(100))
    result_code: Mapped[Optional[int]] = mapped_column()
    result_description: Mapped[Optional[str]] = mapped_column(String(500))
    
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
    payment: Mapped[Optional["Payment"]] = relationship(
        back_populates="mpesa_transaction", 
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<MPESTATransaction {self.transaction_id}>"


class ServiceChargePlan(Base):
    """
    Service charge plan model.
    
    Defines templates for service charge billing.
    Service charges are recurring costs for estate maintenance.
    
    Attributes:
        id: Integer primary key
        name: Plan name
        description: Plan description
        base_amount: Base service charge amount
        rate_per_sq_m: Optional rate per square meter
        effective_from: When the plan becomes effective
        effective_to: When the plan ends (optional)
        is_active: Whether the plan is active
        created_at: Record creation timestamp
        service_charges: List of service charges using this plan
    """
    
    __tablename__ = "service_charge_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    
    # Financial details
    base_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    rate_per_sq_m: Mapped[Optional[float]] = mapped_column(Numeric(10, 4), default=0)
    
    # Date range
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now()
    )

    # Relationships
    service_charges: Mapped[list["ServiceCharge"]] = relationship(
        back_populates="plan", 
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<ServiceChargePlan {self.name}>"


class ServiceCharge(Base):
    """
    Service charge model.
    
    Represents a service charge bill for a property.
    Service charges cover estate maintenance, security, etc.
    
    Status values:
    - pending: Not yet paid
    - paid: Fully paid
    - overdue: Past due date
    
    Attributes:
        id: Integer primary key
        plan_id: Optional reference to service charge plan
        plot_id: Foreign key to plots table
        billing_period: First day of the billing month
        amount_due: Total amount due
        amount_paid: Amount already paid
        carry_forward: Amount carried forward to next period
        status: Current status
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        plan: The associated ServiceChargePlan
        plot: The associated Plot
    """
    
    __tablename__ = "service_charges"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Optional plan reference
    plan_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("service_charge_plans.id")
    )
    
    # Required reference
    plot_id: Mapped[int] = mapped_column(ForeignKey("plots.id"))
    
    # Billing details
    billing_period: Mapped[date] = mapped_column(Date, nullable=False)
    amount_due: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    carry_forward: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    
    # Status: pending, paid, overdue
    status: Mapped[str] = mapped_column(
        String(20), 
        default="pending"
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
    plan: Mapped[Optional["ServiceChargePlan"]] = relationship(
        back_populates="service_charges", 
        lazy="selectin"
    )
    plot: Mapped["Plot"] = relationship(back_populates="service_charges", lazy="selectin")

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<ServiceCharge {self.id}:{self.billing_period}>"


class ExpenseCategory(Base):
    """
    Expense category model.
    
    Categories for classifying expenses. Each expense belongs
    to one category for reporting and budgeting.
    
    Default categories:
    - Security: Security related expenses
    - Maintenance: Property maintenance
    - Utilities: Water, electricity, etc.
    - Salaries: Staff salaries
    - Supplies: Office and cleaning supplies
    
    Attributes:
        id: Integer primary key
        name: Category name
        code: Unique category code
        description: Category description
        budgeted_amount: Annual budget for this category
        is_active: Whether the category is active
        created_at: Record creation timestamp
        expenses: List of expenses in this category
    """
    
    __tablename__ = "expense_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    
    budgeted_amount: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now()
    )

    # Relationships
    expenses: Mapped[list["Expense"]] = relationship(
        back_populates="category", 
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<ExpenseCategory {self.name}>"


class Expense(Base):
    """
    Expense model.
    
    Records expenses incurred by the estate.
    Expenses are typically entered by administrators and
    can be approved before payment.
    
    Status values:
    - pending: Expense recorded but not approved
    - approved: Expense approved for payment
    - paid: Expense paid
    
    Attributes:
        id: Integer primary key
        category_id: Optional reference to expense category
        vendor_name: Name of the vendor/service provider
        amount: Expense amount
        expense_date: Date of expense
        description: Expense description
        receipt_url: URL to receipt document
        status: Current status
        approved_by: User who approved the expense
        approved_at: When the expense was approved
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        category: The associated ExpenseCategory
    """
    
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Optional category reference
    category_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("expense_categories.id")
    )
    
    # Expense details
    vendor_name: Mapped[Optional[str]] = mapped_column(String(255))
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    receipt_url: Mapped[Optional[str]] = mapped_column(String(500))
    
    # Status: pending, approved, paid
    status: Mapped[str] = mapped_column(
        String(20), 
        default="pending"
    )
    
    # Approval tracking
    approved_by: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    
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
    category: Mapped[Optional["ExpenseCategory"]] = relationship(
        back_populates="expenses", 
        lazy="selectin"
    )

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Expense {self.id}:{self.amount}>"