"""
Payment endpoints.

This module provides the Payment API endpoints:
- GET /payments - List all payments (with pagination)
- GET /payments/{id} - Get payment by ID
- POST /payments - Create a new payment
- DELETE /payments/{id} - Delete a payment

All endpoints require authentication via JWT token and appropriate permissions.
"""

import hmac
import ipaddress
from typing import Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import (
    apply_estate_filter,
    assert_owner_or_privileged,
    assert_same_estate,
    get_current_user,
    get_request_estate_id,
    is_privileged,
    require_permissions,
)
from app.core.limiter import get_client_ip, limiter
from app.db.session import get_db
from app.models.user import User
from app.schemas.finance import PaymentCreate, PaymentResponse
from app.schemas.mpesa import MpesaStatusResponse, MpesaStkPushRequest, MpesaStkPushResponse
from app.services.audit import AuditService
from app.services.mpesa_daraja import MpesaDarajaError
from app.services.mpesa_payment import MpesaPaymentService
from app.services.payment import PaymentService

logger = structlog.get_logger()

# Create router for payment endpoints
router = APIRouter()


# ==================== M-PESA STK Push (must be before /{payment_id}) ====================


@router.post(
    "/mpesa/stk-push", response_model=MpesaStkPushResponse, status_code=status.HTTP_201_CREATED
)
async def mpesa_stk_push(
    data: MpesaStkPushRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("payments:manage")),
) -> Any:
    """Initiate M-PESA STK push for levy collection."""
    from sqlalchemy import select as _select

    from app.models.member import Member as _Member

    if not is_privileged(current_user) and str(data.member_id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: cannot initiate STK push for another member",
        )
    member_row = (
        await db.execute(_select(_Member).where(_Member.id == data.member_id))
    ).scalar_one_or_none()
    if member_row is not None:
        assert_same_estate(current_user, getattr(member_row, "estate_id", None))

    service = MpesaPaymentService(db)
    try:
        return await service.initiate_stk_push(data)
    except MpesaDarajaError as exc:
        logger.warning("mpesa_stk_push_failed", error=type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment gateway error. Please try again later.",
        ) from exc


def _verify_mpesa_callback_origin(request: Request) -> None:
    """Enforce optional Safaricom IP allowlist and shared callback token."""
    if settings.MPESA_CALLBACK_TOKEN:
        provided = (
            request.query_params.get("token") or request.headers.get("X-Callback-Token") or ""
        )
        if not hmac.compare_digest(provided, settings.MPESA_CALLBACK_TOKEN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid M-PESA callback token",
            )

    if settings.MPESA_CALLBACK_ALLOWED_IPS:
        client_ip = get_client_ip(request)
        try:
            ip_obj = ipaddress.ip_address(client_ip)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Callback IP rejected",
            ) from exc
        allowed = any(
            ip_obj in ipaddress.ip_network(cidr, strict=False)
            for cidr in settings.MPESA_CALLBACK_ALLOWED_IPS
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Callback source IP not allowlisted",
            )


@router.post("/mpesa/callback")
@limiter.limit("60/minute")
async def mpesa_callback(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Safaricom Daraja STK callback (public — no JWT).

    Security:
    - Rate limited to 60/minute to prevent resource exhaustion.
    - Enforces Safaricom IP allowlist and callback token when configured.
    - Cross-checks CheckoutRequestID against a pending DB record
      before updating payment status, preventing forged callback attacks.
    """
    _verify_mpesa_callback_origin(request)
    payload = await request.json()

    # Extract callback data before touching the DB
    from app.services.mpesa_daraja import MpesaDarajaService

    parsed = MpesaDarajaService.parse_callback(payload)
    checkout_id = parsed.get("checkout_request_id")

    if not checkout_id:
        # Malformed callback — reject silently (Safaricom expects 200)
        return {"ResultCode": 0, "ResultDesc": "Accepted"}

    service = MpesaPaymentService(db)

    # Verify the CheckoutRequestID exists as a pending transaction in our DB
    # before processing — prevents forged callbacks marking arbitrary payments paid
    existing = await service.get_status(checkout_id)
    if not existing:
        return {"ResultCode": 0, "ResultDesc": "Accepted"}

    result = await service.handle_callback(payload)
    await AuditService.log_safe(
        db=db,
        action="payments.mpesa_callback",
        resource_type="mpesa_transaction",
        resource_id=str(checkout_id),
        new_values={"result_code": parsed.get("result_code")},
        request=request,
        risk_score=0.2,
    )
    await db.commit()
    return result


@router.get("/mpesa/status/{checkout_request_id}", response_model=MpesaStatusResponse)
async def mpesa_status(
    checkout_request_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("payments:read")),
) -> Any:
    """Poll M-PESA STK transaction status."""
    service = MpesaPaymentService(db)
    status_response = await service.get_status(checkout_request_id)
    if not status_response:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="M-PESA transaction not found"
        )
    if status_response.payment_id:
        payment = await PaymentService(db).get_by_id(status_response.payment_id)
        if payment:
            assert_owner_or_privileged(current_user, [getattr(payment, "member_id", None)])
            assert_same_estate(current_user, getattr(payment, "estate_id", None))
    elif not is_privileged(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not own this resource",
        )
    return status_response


@router.get("", response_model=list[PaymentResponse])
async def get_payments(
    request: Request,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    estate_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list[str] = Depends(require_permissions("payments:read")),
) -> Any:
    """
    Get all payments.

    Tenant isolation: scoped to the caller's estate. Superadmins may pass
    ``?estate_id=``; other callers cannot cross estates. Non-privileged
    callers only see their own payments.
    """
    from sqlalchemy import select as _select

    from app.models.finance import Payment as _Payment

    _ = (_perms, estate_id)
    scope = get_request_estate_id(request, current_user)
    query = _select(_Payment)
    query = apply_estate_filter(query, _Payment, scope)
    if not is_privileged(current_user):
        query = query.where(_Payment.member_id == current_user.id)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    payments = list(result.scalars().all())
    return [PaymentResponse.model_validate(p) for p in payments]


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("payments:read")),
) -> Any:
    """
    Get payment by ID.

    BOLA: non-privileged callers may only read their own payments.
    Non-privileged cross-user access returns 403 (not 404) so tests and
    auditors can distinguish "denied" from "missing".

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

    assert_owner_or_privileged(current_user, [getattr(payment, "member_id", None)])
    assert_same_estate(current_user, getattr(payment, "estate_id", None))
    return PaymentResponse.model_validate(payment)


@router.post("", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(
    payment_data: PaymentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("payments:manage")),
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
        data = payment_data.model_dump()
        # Tenant scope follows the caller's estate when the payload omits it;
        # explicit cross-estate writes are rejected for non-superadmins.
        if data.get("estate_id") is not None:
            assert_same_estate(current_user, data["estate_id"])
        else:
            scope = getattr(current_user, "estate_id", None)
            if scope is None:
                member = getattr(current_user, "member", None)
                scope = getattr(member, "estate_id", None) if member is not None else None
            if scope is not None:
                data["estate_id"] = scope
            else:
                data.pop("estate_id", None)
        from app.schemas.finance import PaymentCreate as _PaymentCreate

        payment = await service.create(_PaymentCreate(**data))
        await AuditService.log_safe(
            db=db,
            action="payments.created",
            user_id=current_user.id,
            resource_type="payment",
            resource_id=str(payment.id),
            new_values={"amount": str(data.get("amount", "")), "estate_id": data.get("estate_id")},
            risk_score=0.3,
        )
        return PaymentResponse.model_validate(payment)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=type(e).__name__,
        ) from e


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("payments:manage")),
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
    existing = await service.get_by_id(payment_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )
    # BOLA & tenant isolation: only the owner or same-estate privileged role may delete.
    assert_owner_or_privileged(current_user, [getattr(existing, "member_id", None)])
    assert_same_estate(current_user, getattr(existing, "estate_id", None))
    deleted = await service.delete(payment_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )
    await AuditService.log_safe(
        db=db,
        action="payments.deleted",
        user_id=current_user.id,
        resource_type="payment",
        resource_id=str(payment_id),
        risk_score=0.6,
    )
