"""
Payment endpoints.

This module provides the Payment API endpoints:
- GET /payments - List all payments (with pagination)
- GET /payments/{id} - Get payment by ID
- POST /payments - Create a new payment
- DELETE /payments/{id} - Delete a payment

All endpoints require authentication via JWT token and appropriate permissions.
"""

from typing import Any, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.finance import PaymentCreate, PaymentResponse
from app.services.payment import PaymentService

# Create router for payment endpoints
router = APIRouter()


@router.get("/", response_model=List[PaymentResponse])
async def get_payments(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("payments:read")),
) -> Any:
    """
    Get all payments.
    
    Returns a paginated list of all payment records.
    Requires 'payments:read' permission.
    
    Args:
        skip: Number of records to skip (for pagination)
        limit: Maximum number of records to return
        db: Database session
        current_user: Authenticated user (loaded from JWT token)
        
    Returns:
        List of PaymentResponse objects
    """
    service = PaymentService(db)
    payments = await service.get_all(skip=skip, limit=limit)
    return [PaymentResponse.model_validate(p) for p in payments]


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("payments:read")),
) -> Any:
    """
    Get payment by ID.
    
    Returns details about a specific payment.
    Requires 'payments:read' permission.
    
    Args:
        payment_id: Integer ID of the payment
        db: Database session
        current_user: Authenticated user (loaded from JWT token)
        
    Returns:
        PaymentResponse with payment details
        
    Raises:
        HTTPException: 404 if payment not found
    """
    service = PaymentService(db)
    payment = await service.get_by_id(payment_id)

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
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("payments:manage")),
) -> Any:
    """
    Create a new payment.
    
    Creates a payment record for a member.
    Payments represent money received from members.
    Requires 'payments:manage' permission.
    
    Args:
        payment_data: Payment creation data
        db: Database session
        current_user: Authenticated user (loaded from JWT token)
        
    Returns:
        PaymentResponse with created payment
    """
    service = PaymentService(db)
    
    try:
        payment = await service.create(payment_data)
        return PaymentResponse.model_validate(payment)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("payments:manage")),
) -> None:
    """
    Delete a payment.
    
    Removes the payment record from the system.
    Requires 'payments:manage' permission.
    
    Args:
        payment_id: Integer ID of the payment
        db: Database session
        current_user: Authenticated user (loaded from JWT token)
        
    Raises:
        HTTPException: 404 if payment not found
    """
    service = PaymentService(db)
    deleted = await service.delete(payment_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )