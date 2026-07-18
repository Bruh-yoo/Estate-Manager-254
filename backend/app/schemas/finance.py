"""Finance schemas."""

from datetime import date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ContributionPlanBase(BaseModel):
    """Base contribution plan schema."""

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
    """Contribution plan update schema."""

    name: Optional[str] = None
    description: Optional[str] = None
    contribution_type: Optional[str] = None
    base_amount: Optional[float] = None
    discount_rate: Optional[float] = None
    penalty_rate: Optional[float] = None
    penalty_cap: Optional[float] = None
    is_active: Optional[bool] = None


class ContributionBase(BaseModel):
    """Base contribution schema."""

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
    """Contribution update schema."""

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
    """Contribution response schema."""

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
        from_attributes = True


class PaymentBase(BaseModel):
    """Base payment schema."""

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


class PaymentResponse(BaseModel):
    """Payment response schema."""

    id: int
    member_id: UUID
    contribution_id: Optional[int] = None
    amount: float
    payment_date: date
    payment_method: str
    reference: Optional[str] = None
    status: str

    class Config:
        from_attributes = True