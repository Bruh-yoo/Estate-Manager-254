"""
Finance API schemas - Pydantic request/response models for GL accounting.
"""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# GL Account Schemas

class GLAccountBase(BaseModel):
    """Base GL account schema."""
    code: str = Field(..., min_length=1, max_length=20, description="Account code")
    name: str = Field(..., min_length=1, max_length=255, description="Account name")
    account_type: str = Field(
        ..., description="asset, liability, equity, revenue, or expense"
    )
    description: Optional[str] = Field(None, description="Account description")
    requires_reconciliation: bool = Field(False, description="Requires reconciliation")
    is_active: bool = Field(True, description="Account is active")


class GLAccountCreate(GLAccountBase):
    """Schema for creating GL accounts."""


class GLAccountUpdate(BaseModel):
    """Schema for updating GL accounts."""
    name: Optional[str] = None
    description: Optional[str] = None
    requires_reconciliation: Optional[bool] = None
    is_active: Optional[bool] = None


class GLAccountResponse(GLAccountBase):
    """Schema for GL account responses."""
    id: int
    balance: Decimal = Field(..., description="Current account balance")
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Transaction Schemas

class TransactionBase(BaseModel):
    """Base transaction schema."""
    gl_account_id: int = Field(..., description="GL account ID")
    transaction_date: date = Field(..., description="Transaction date")
    amount: Decimal = Field(..., gt=0, description="Transaction amount")
    transaction_type: str = Field(..., description="debit or credit")
    description: str = Field(..., min_length=1, max_length=500)
    reference: Optional[str] = Field(None, max_length=100, description="Invoice/check number")
    source: Optional[str] = Field(None, max_length=100, description="payment, manual, import")


class TransactionCreate(TransactionBase):
    """Schema for creating transactions."""


class TransactionUpdate(BaseModel):
    """Schema for updating transactions."""
    description: Optional[str] = None
    reference: Optional[str] = None
    is_reconciled: Optional[bool] = None


class TransactionResponse(TransactionBase):
    """Schema for transaction responses."""
    id: int
    is_reconciled: bool
    reconciled_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Reconciliation Schemas

class ReconciliationBase(BaseModel):
    """Base reconciliation schema."""
    gl_account_id: int
    reconciliation_date: date
    book_balance: Decimal = Field(..., description="Balance per books")
    bank_balance: Decimal = Field(..., description="Balance per bank")
    notes: Optional[str] = None


class ReconciliationCreate(ReconciliationBase):
    """Schema for creating reconciliation records."""


class ReconciliationResponse(ReconciliationBase):
    """Schema for reconciliation responses."""
    id: int
    difference: Decimal = Field(..., description="Difference between book and bank")
    is_balanced: bool = Field(..., description="If difference is zero")
    reconciled_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Trial Balance Schemas

class TrialBalanceResponse(BaseModel):
    """Trial balance response."""
    id: int
    as_of_date: date
    total_debits: Decimal
    total_credits: Decimal
    is_balanced: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TrialBalanceDetailResponse(BaseModel):
    """Detailed trial balance with account breakdown."""
    as_of_date: date
    accounts: List[GLAccountResponse] = Field(..., description="GL accounts with balances")
    total_debits: Decimal
    total_credits: Decimal
    is_balanced: bool


# Cash Flow Forecast Schemas

class CashFlowForecastBase(BaseModel):
    """Base cash flow forecast schema."""
    month: int = Field(..., ge=1, le=12, description="Month (1-12)")
    year: int = Field(..., ge=2020, le=2100, description="Year")
    opening_balance: Decimal = Field(..., description="Opening cash balance")
    projected_inflows: Decimal = Field(..., ge=0, description="Projected cash inflows")
    projected_outflows: Decimal = Field(..., ge=0, description="Projected cash outflows")
    confidence_level: str = Field("medium", description="low, medium, or high")
    notes: Optional[str] = None


class CashFlowForecastCreate(CashFlowForecastBase):
    """Schema for creating cash flow forecasts."""


class CashFlowForecastResponse(CashFlowForecastBase):
    """Schema for cash flow forecast responses."""
    id: int
    forecast_date: date
    projected_closing_balance: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CashFlowForecastDetailResponse(BaseModel):
    """Detailed cash flow forecast with multiple months."""
    forecasts: List[CashFlowForecastResponse]
    total_inflows: Decimal
    total_outflows: Decimal
    ending_balance: Decimal


# Financial Reports

class AccountSummary(BaseModel):
    """Summary of account activity."""
    account_id: int
    account_code: str
    account_name: str
    account_type: str
    opening_balance: Decimal
    total_debits: Decimal
    total_credits: Decimal
    closing_balance: Decimal
    transaction_count: int


class FinancialSummary(BaseModel):
    """Overall financial summary."""
    as_of_date: date
    assets_total: Decimal
    liabilities_total: Decimal
    equity_total: Decimal
    revenue_total: Decimal
    expense_total: Decimal
    net_income: Decimal
    accounts: List[AccountSummary]


# Error Responses

# =========================================================================
# Contribution Plan Schemas
# =========================================================================

class ContributionPlanBase(BaseModel):
    """Base contribution plan schema."""
    name: str = Field(..., max_length=255)
    contribution_type: str = Field(..., description="monthly, first, second")
    base_amount: Decimal = Field(..., gt=0)
    description: Optional[str] = None


class ContributionPlanCreate(ContributionPlanBase):
    """Contribution plan creation schema."""


class ContributionPlanUpdate(BaseModel):
    """Contribution plan update schema."""
    name: Optional[str] = None
    base_amount: Optional[Decimal] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ContributionPlanResponse(ContributionPlanBase):
    """Contribution plan response schema."""
    id: int
    is_active: bool = True
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Contribution Schemas
# =========================================================================

class ContributionBase(BaseModel):
    """Base contribution schema with common fields."""
    member_id: UUID
    plot_id: int
    plan_id: Optional[int] = None
    estate_id: Optional[int] = None
    due_date: date
    amount_due: Decimal = Field(..., gt=0)
    amount_paid: Decimal = Field(default=Decimal("0"), ge=0)
    penalty_applied: Decimal = Field(default=Decimal("0"), ge=0)
    carry_forward: Decimal = Field(default=Decimal("0"), ge=0)
    status: Optional[str] = "pending"
    reference_number: Optional[str] = None


class ContributionCreate(ContributionBase):
    """Contribution creation schema."""


class ContributionUpdate(BaseModel):
    """Contribution update schema."""
    due_date: Optional[date] = None
    amount_due: Optional[Decimal] = None
    amount_paid: Optional[Decimal] = None
    penalty_applied: Optional[Decimal] = None
    carry_forward: Optional[Decimal] = None
    status: Optional[str] = None
    reference_number: Optional[str] = None


class ContributionResponse(BaseModel):
    """Contribution response schema."""
    id: int
    plan_id: Optional[int] = None
    plot_id: int
    member_id: UUID
    estate_id: Optional[int] = None
    due_date: date
    amount_due: Decimal
    amount_paid: Decimal
    penalty_applied: Decimal
    carry_forward: Decimal
    status: str
    reference_number: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Payment Schemas
# =========================================================================

class PaymentBase(BaseModel):
    """Base payment schema with common fields."""
    member_id: UUID
    contribution_id: Optional[int] = None
    estate_id: Optional[int] = None
    amount: Decimal = Field(..., gt=0)
    payment_date: date
    payment_method: str = Field(..., description="mpesa, bank, cash, quickbooks")
    reference: Optional[str] = None
    status: Optional[str] = "completed"


class PaymentCreate(PaymentBase):
    """Payment creation schema."""


class PaymentUpdate(BaseModel):
    """Payment update schema."""
    amount: Optional[Decimal] = None
    payment_date: Optional[date] = None
    payment_method: Optional[str] = None
    reference: Optional[str] = None
    status: Optional[str] = None


class PaymentResponse(BaseModel):
    """Payment response schema."""
    id: int
    member_id: UUID
    contribution_id: Optional[int] = None
    estate_id: Optional[int] = None
    amount: Decimal
    payment_date: date
    payment_method: str
    reference: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================================================================
# Error Responses
# =========================================================================

class FinanceErrorResponse(BaseModel):
    """Error response for finance operations."""
    error: str
    detail: str
    timestamp: datetime
