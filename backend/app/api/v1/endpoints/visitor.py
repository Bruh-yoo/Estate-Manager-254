"""
Visitor Management API endpoints.

This module provides visitor management endpoints:
- Visitor registration (resident-initiated, auth-only)
- Visitor check-in (security role required)
- Visitor check-out (security role required)
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    apply_optional_estate_scope,
    assert_same_estate,
    get_caller_estate_id,
    get_current_user,
    require_roles,
)
from app.db.session import get_db
from app.models.user import User
from app.models.visitor import VisitorRegistration
from app.schemas.combined_modules import (
    VisitorLogResponse,
    VisitorRegistrationCreate,
    VisitorRegistrationResponse,
)
from app.schemas.visitor_approval import VisitorSafeResponse
from app.services.audit import AuditService
from app.services.combined_services import DomainServicesHub

router = APIRouter()


@router.get("/pending", response_model=list[VisitorSafeResponse])
async def list_pending_visitors(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_roles("admin", "superadmin")),
    skip: int = 0,
    limit: int = 100,
) -> list[VisitorRegistration]:
    """List pending visitor requests for the caller's estate (admin only)."""
    query = apply_optional_estate_scope(
        select(VisitorRegistration).where(VisitorRegistration.status == "pending"),
        VisitorRegistration,
        current_user,
    )
    result = await db.execute(
        query.order_by(VisitorRegistration.expected_check_in).offset(skip).limit(limit)
    )
    return list(result.scalars().all())


async def _set_visitor_decision(
    registration_id: int,
    decision: str,
    db: AsyncSession,
    current_user: User,
) -> VisitorRegistration:
    """Approve or reject a pending request within the current tenant."""
    query = apply_optional_estate_scope(
        select(VisitorRegistration).where(VisitorRegistration.id == registration_id),
        VisitorRegistration,
        current_user,
    )
    result = await db.execute(query.with_for_update())
    registration = result.scalar_one_or_none()
    if registration is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Visitor registration not found",
        )
    if registration.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending visitor registrations can be approved or rejected",
        )

    registration.status = decision
    await AuditService.log_safe(
        db,
        action=f"visitor.{decision}",
        user_id=current_user.id,
        resource_type="visitor_registration",
        resource_id=str(registration.id),
        old_values={"status": "pending"},
        new_values={"status": decision},
        estate_id=registration.estate_id,
    )
    await db.commit()
    await db.refresh(registration)
    return registration


@router.post("/{registration_id}/approve", response_model=VisitorSafeResponse)
async def approve_visitor(
    registration_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_roles("admin", "superadmin")),
) -> VisitorRegistration:
    """Approve a pending visitor request (admin only)."""
    return await _set_visitor_decision(registration_id, "approved", db, current_user)


@router.post("/{registration_id}/reject", response_model=VisitorSafeResponse)
async def reject_visitor(
    registration_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_roles("admin", "superadmin")),
) -> VisitorRegistration:
    """Reject a pending visitor request (admin only)."""
    return await _set_visitor_decision(registration_id, "rejected", db, current_user)


@router.post(
    "/register", response_model=VisitorRegistrationResponse, status_code=status.HTTP_201_CREATED
)
async def register_visitor(
    data: VisitorRegistrationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Register a new visitor.

    Auth-only (no role gate): residents pre-register their own visitors.
    Security staff use POST /gate/access for ad-hoc gate access.
    """
    service = DomainServicesHub(db)
    registration = await service.register_visitor(
        visitor_name=data.visitor_name,
        purpose=data.purpose,
        host_member_id=current_user.id,
        expected_check_in=data.expected_check_in,
        expected_check_out=data.expected_check_out,
        user_id=current_user.id,
        visitor_phone=data.visitor_phone,
    )
    registration.estate_id = get_caller_estate_id(current_user)
    await AuditService.log_safe(
        db,
        action="visitor.registered",
        user_id=current_user.id,
        resource_type="visitor_registration",
        resource_id=str(getattr(registration, "id", "")),
        estate_id=registration.estate_id,
    )
    await db.commit()
    return registration


@router.post("/{registration_id}/check-in", response_model=VisitorLogResponse)
async def check_in_visitor(
    registration_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Check in a visitor.

    Requires security, admin, or superadmin role — only security personnel
    should be able to mark visitors as arrived at the gate.
    """
    # Verify the visitor registration exists before creating a log
    result = await db.execute(
        select(VisitorRegistration).where(VisitorRegistration.id == registration_id)
    )
    registration = result.scalar_one_or_none()
    if registration is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Visitor registration not found",
        )
    assert_same_estate(current_user, getattr(registration, "estate_id", None))
    service = DomainServicesHub(db)
    log = await service.check_in_visitor(registration_id, current_user.id)
    await AuditService.log_safe(
        db,
        action="visitor.checked_in",
        user_id=current_user.id,
        resource_type="visitor_registration",
        resource_id=str(registration_id),
        estate_id=getattr(registration, "estate_id", None),
    )
    await db.commit()
    return log


@router.post("/{registration_id}/check-out", response_model=VisitorLogResponse)
async def check_out_visitor(
    registration_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Check out a visitor.

    Requires security, admin, or superadmin role — only security personnel
    should be able to close out visitor logs.
    """
    # Verify the visitor registration exists before creating a log
    result = await db.execute(
        select(VisitorRegistration).where(VisitorRegistration.id == registration_id)
    )
    registration = result.scalar_one_or_none()
    if registration is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Visitor registration not found",
        )
    assert_same_estate(current_user, getattr(registration, "estate_id", None))
    service = DomainServicesHub(db)
    log = await service.check_out_visitor(registration_id, current_user.id)
    await AuditService.log_safe(
        db,
        action="visitor.checked_out",
        user_id=current_user.id,
        resource_type="visitor_registration",
        resource_id=str(registration_id),
        estate_id=getattr(registration, "estate_id", None),
    )
    await db.commit()
    return log
