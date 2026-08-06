"""M-PESA Daraja API schemas."""

from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MpesaStkPushRequest(BaseModel):
    """Initiate STK push payment."""
    member_id: UUID
    amount: Decimal = Field(..., gt=0)
    phone_number: str = Field(..., min_length=9, max_length=15)
    contribution_id: Optional[int] = None
    account_reference: Optional[str] = Field(None, max_length=12)
    description: Optional[str] = Field("Estate levy payment", max_length=100)


class MpesaStkPushResponse(BaseModel):
    """STK push initiation response."""
    payment_id: int
    mpesa_transaction_id: int
    checkout_request_id: str
    merchant_request_id: str
    status: str
    message: str
    simulated: bool = False


class MpesaStatusResponse(BaseModel):
    """M-PESA transaction status."""
    checkout_request_id: str
    payment_id: Optional[int] = None
    status: str
    result_code: Optional[int] = None
    result_description: Optional[str] = None
    mpesa_receipt_number: Optional[str] = None
    amount: Optional[Decimal] = None
    phone_number: Optional[str] = None
