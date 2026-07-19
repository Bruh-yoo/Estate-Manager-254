"""
Payment endpoints.

This module provides the Payment API endpoints:
- GET /payments - List all payments (with pagination)
- GET /payments/{id} - Get payment by ID
- POST /payments - Create a new payment
- DELETE /payments/{id} - Delete a payment

All endpoints require authentication via JWT token.
"""

from typing import Any, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import oauth2_scheme
from app.db.session import get_db
from app.models.finance import Payment
from app.schemas.finance import PaymentCreate, PaymentResponse

# Create router for payment endpoints
router = APIRouter()


@router.get("/", response_model=List[PaymentResponse])
async def get_payments(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Get all payments.
    
    Returns a paginated list of all payment records.
    
    Args:
        skip: Number of records to skip (for pagination)
        limit: Maximum number of records to return
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        List of PaymentResponse objects
    """
    result = await db.execute(select(Payment).offset(skip).limit(limit))
    payments = result.scalars().all()
    return [PaymentResponse.model_validate(p) for p in payments]


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Get payment by ID.
    
    Returns details about a specific payment.
    
    Args:
        payment_id: Integer ID of the payment
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        PaymentResponse with payment details
        
    Raises:
        HTTPException: 404 if payment not found
    """
    result = await db.execute(select(Payment).where(Payment.id == payment_id))
    payment = result.scalar_one_or_none()

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )

    return PaymentResponse.model_validate(payment)


@router.post("/", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(
    payment_data: PaymentCreate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Create a new payment.
    
    Creates a payment record for a member.
    Payments represent money received from members.
    
    Args:
        payment_data: Payment creation data
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        PaymentResponse with created payment
    """
    payment = Payment(
        member_id=payment_data.member_id,
        contribution_id=payment_data.contribution_id,
        amount=payment_data.amount,
        payment_date=payment_data.payment_date,
        payment_method=payment_data.payment_method,
        reference=payment_data.reference,
        status=payment_data.status,
    )

    db.add(payment)
    await db.commit()
    await db.refresh(payment)

    return PaymentResponse.model_validate(payment)


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> None:
    """
    Delete a payment.
    
    Removes the payment record from the system.
    
    Args:
        payment_id: Integer ID of the payment
        db: Database session
        token: JWT token (validated but not used)
        
    Raises:
        HTTPException: 404 if payment not found
    """
    result = await db.execute(select(Payment).where(Payment.id == payment_id))
    payment = result.scalar_one_or_none()

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )

    await db.delete(payment)
    await db.commit()