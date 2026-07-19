"""
Finance schemas.

This module defines Pydantic models for financial requests and responses.
Pydantic provides automatic validation and serialization for API data.

The schemas cover:
- Contribution plans and contributions
- Payments
- Service charges
- Expenses
"""

from datetime import date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# =========================================================================
# Contribution Plan Schemas
# =========================================================================

class ContributionPlanBase(BaseModel):
    """
    Base contribution plan schema.
    
    Contains the common fields for contribution plan operations.
    
    Attributes:
        name: Plan name
        description: Plan description
        contribution_type: Type of contribution (first, second, monthly)
        base_amount: Base contribution amount
        discount_rate: Optional discount rate
        penalty_rate: Daily penalty rate for overdue payments
        penalty_cap: Maximum penalty amount
        is_active: Whether the plan is active
    """
    
    name: str = Field(..., max_length=100)
    description: Optional[str] = None
    contribution_type: str = Field(..., max_length=50)  # first, second, monthly
    base_amount: float
    discount_rate: Optional[float] = 0
    penalty_rate: Optional[float] = 0
    penalty_cap: Optional[float] = 0
    is_active: Optional[bool] = True


class ContributionPlanCreate(ContributionPlanBase):
    """Contribution plan creation schema."""
    
    pass


class ContributionPlanUpdate(BaseModel):
    """
    Contribution plan update schema.
    
    All fields are optional for partial updates.
    """
    
    name: Optional[str] = None
    description: Optional[str] = None
    contribution_type: Optional[str] = None
    base_amount: Optional[float] = None
    discount_rate: Optional[float] = None
    penalty_rate: Optional[float] = None
    penalty_cap: Optional[float] = None
    is_active: Optional[bool] = None


# =========================================================================
# Contribution Schemas
# =========================================================================

class ContributionBase(BaseModel):
    """
    Base contribution schema.
    
    Contains the common fields for contribution operations.
    
    Attributes:
        plan_id: Optional reference to contribution plan
        plot_id: Foreign key to plots table
        member_id: Foreign key to members table
        due_date: Date when contribution is due
        amount_due: Total amount due
        amount_paid: Amount already paid
        status: Current status
        reference_number: Optional reference number
    """
    
    plan_id: Optional[int] = None
    plot_id: int
    member_id: UUID
    due_date: date
    amount_due: float
    amount_paid: Optional[float] = 0
    status: Optional[str] = "pending"
    reference_number: Optional[str] = None


class ContributionCreate(ContributionBase):
    """Contribution creation schema."""
    
    pass


class ContributionUpdate(BaseModel):
    """
    Contribution update schema.
    
    All fields are optional for partial updates.
    """
    
    plan_id: Optional[int] = None
    plot_id: Optional[int] = None
    member_id: Optional[UUID] = None
    due_date: Optional[date] = None
    amount_due: Optional[float] = None
    amount_paid: Optional[float] = None
    penalty_applied: Optional[float] = None
    carry_forward: Optional[float] = None
    status: Optional[str] = None
    reference_number: Optional[str] = None


class ContributionResponse(BaseModel):
    """
    Contribution response schema.
    
    Used for returning contribution data in API responses.
    
    Attributes:
        id: Integer ID
        plan_id: Optional reference to contribution plan
        plot_id: Foreign key to plots table
        member_id: Foreign key to members table
        due_date: Date when contribution is due
        amount_due: Total amount due
        amount_paid: Amount already paid
        penalty_applied: Penalty amount added
        carry_forward: Amount carried forward
        status: Current status
        reference_number: Optional reference number
    """
    
    id: int
    plan_id: Optional[int] = None
    plot_id: int
    member_id: UUID
    due_date: date
    amount_due: float
    amount_paid: float
    penalty_applied: float
    carry_forward: float
    status: str
    reference_number: Optional[str] = None

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True


# =========================================================================
# Payment Schemas
# =========================================================================

class PaymentBase(BaseModel):
    """
    Base payment schema.
    
    Contains the common fields for payment operations.
    
    Attributes:
        member_id: Foreign key to members table
        contribution_id: Optional reference to contribution
        amount: Payment amount
        payment_date: Date of payment
        payment_method: Method of payment (mpesa, bank, cash, quickbooks)
        reference: Payment reference number
        status: Current status
    """
    
    member_id: UUID
    contribution_id: Optional[int] = None
    amount: float
    payment_date: date
    payment_method: str = Field(..., max_length=50)  # mpesa, bank, cash, quickbooks
    reference: Optional[str] = None
    status: Optional[str] = "completed"


class PaymentCreate(PaymentBase):
    """Payment creation schema."""
    
    pass


class PaymentUpdate(BaseModel):
    """
    Payment update schema.
    
    All fields are optional for partial updates.
    """
    
    member_id: Optional[UUID] = None
    contribution_id: Optional[int] = None
    amount: Optional[float] = None
    payment_date: Optional[date] = None
    payment_method: Optional[str] = None
    reference: Optional[str] = None
    status: Optional[str] = None


class PaymentResponse(BaseModel):
    """
    Payment response schema.
    
    Used for returning payment data in API responses.
    
    Attributes:
        id: Integer ID
        member_id: Foreign key to members table
        contribution_id: Optional reference to contribution
        amount: Payment amount
        payment_date: Date of payment
        payment_method: Method of payment
        reference: Payment reference number
        status: Current status
    """
    
    id: int
    member_id: UUID
    contribution_id: Optional[int] = None
    amount: float
    payment_date: date
    payment_method: str
    reference: Optional[str] = None
    status: str

    class Config:
        """Pydantic configuration for ORM mode."""
        from_attributes = True