"""
Gate Control API endpoints.
"""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    assert_same_estate,
    get_caller_estate_id,
    get_current_user,
    require_roles,
)
from app.db.session import get_db
from app.models.gate import GateAccess
from app.models.user import User
from app.schemas.combined_modules import (
    GateAccessCreate,
    GateAccessLogResponse,
    GateAccessResponse,
    GateAccessValidation,
)
from app.services.audit import AuditService
from app.services.combined_services import DomainServicesHub

router = APIRouter()


@router.post("/access", response_model=GateAccessResponse, status_code=status.HTTP_201_CREATED)
async def grant_access(
    data: GateAccessCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Grant gate access to a person or vehicle.

    Requires security, admin, or superadmin role. Any authenticated user being
    able to grant access for arbitrary member_ids is a privilege escalation
    vector. Resident visitor pre-registration uses POST /visitor/register.
    """
    service = DomainServicesHub(db)
    member_uuid: UUID | None = None
    if data.member_id:
        if isinstance(data.member_id, UUID):
            member_uuid = data.member_id
        else:
            member_uuid = UUID(str(data.member_id))

    access = await service.grant_access(
        access_type=data.access_type,
        access_level=data.access_level,
        user_id=current_user.id,
        member_id=member_uuid,
        visitor_id=data.visitor_id,
        vehicle_plate=data.vehicle_plate,
        expires_at=data.expires_at,
        reason=data.reason,
    )
    access.estate_id = get_caller_estate_id(current_user)
    await AuditService.log_safe(
        db,
        action="gate.access_granted",
        user_id=current_user.id,
        resource_type="gate_access",
        resource_id=str(getattr(access, "id", "")),
        new_values={"access_type": data.access_type, "access_level": data.access_level},
        estate_id=access.estate_id,
    )
    await db.commit()
    return access


@router.post("/validate", response_model=GateAccessLogResponse)
async def validate_access(
    data: GateAccessValidation,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Validate gate access and log the attempt.

    Requires security, admin, or superadmin role — gate validation writes
    an access log record and must not be callable by unauthenticated callers.
    """
    # Verify the access record exists before logging
    result = await db.execute(
        select(GateAccess).where(GateAccess.id == data.access_id)
    )
    access = result.scalar_one_or_none()
    if access is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Access record not found",
        )
    assert_same_estate(current_user, getattr(access, "estate_id", None))
    service = DomainServicesHub(db)
    is_valid, reason = await service.validate_access(data.access_id)

    log = await service.log_access_attempt(
        access_id=data.access_id,
        access_granted=is_valid,
        reason_denied=reason,
    )
    await AuditService.log_safe(
        db,
        action="gate.access_validated",
        user_id=current_user.id,
        resource_type="gate_access",
        resource_id=str(data.access_id),
        new_values={"granted": is_valid},
        estate_id=getattr(access, "estate_id", None),
        risk_score=0.3 if not is_valid else 0.0,
    )
    await db.commit()
    return log


@router.get("/logs", response_model=dict)
async def list_access_logs(
    access_id: int | None = Query(None),
    granted_only: bool = Query(False, description="Filter to granted-only logs"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """List gate access logs.

    Requires security, admin, or superadmin role — access logs contain
    sensitive security and visitor information.
    """
    service = DomainServicesHub(db)
    logs, total = await service.list_access_logs(
        access_id=access_id,
        granted_only=granted_only,
        skip=skip,
        limit=limit,
    )
    return {
        "items": logs,
        "total": total,
        "skip": skip,
        "limit": limit,
    }
