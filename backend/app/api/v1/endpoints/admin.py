"""Administration endpoints for user, role, and estate management."""

from __future__ import annotations

from typing import Any, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import (
    apply_estate_filter,
    assert_same_estate,
    get_current_user,
    get_request_estate_id,
    is_superadmin,
    require_roles,
)
from app.db.session import get_db
from app.models.estate import Estate
from app.models.user import Role, User, UserRole
from app.services.audit import AuditService
from app.services.estate import EstateService
from app.services.token_blacklist import blacklist_service

router = APIRouter()


class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminUserRolesUpdate(BaseModel):
    roles: List[str] = Field(..., min_length=1, max_length=10)


class AdminEstateSettingsUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    display_name: Optional[str] = Field(None, max_length=255)
    tagline: Optional[str] = Field(None, max_length=255)
    logo_url: Optional[str] = Field(None, max_length=500)
    settings_finance: Optional[dict[str, Any]] = None
    settings_roles: Optional[dict[str, Any]] = None

    @field_validator("logo_url")
    @classmethod
    def validate_logo_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return ""
        lowered = cleaned.lower()
        if not (
            lowered.startswith("https://")
            or lowered.startswith("http://")
            or cleaned.startswith("/")
        ):
            raise ValueError("logo_url must be an http(s) URL or root-relative path")
        return cleaned


def _serialize_admin_user(user: User) -> dict[str, Any]:
    role_names = sorted(
        {ur.role.name for ur in (getattr(user, "roles", None) or []) if getattr(ur, "role", None)}
    )
    return {
        "id": str(user.id),
        "email": user.email,
        "phone": user.phone,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "mfa_enabled": user.mfa_enabled,
        "estate_id": user.estate_id,
        "roles": role_names,
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def _target_role_names(user: User) -> set[str]:
    return {
        ur.role.name for ur in (getattr(user, "roles", None) or []) if getattr(ur, "role", None)
    }


@router.get("/users", response_model=dict)
async def list_admin_users(
    request: Request,
    search: Optional[str] = Query(None, max_length=100),
    estate_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Any = Depends(require_roles("superadmin", "admin")),
) -> Any:
    """List users within the administrator's estate (or selected estate for superadmin)."""
    scope = get_request_estate_id(request, current_user)
    query = select(User).options(selectinload(User.roles).selectinload(UserRole.role))
    count_stmt = select(func.count(User.id))

    if not is_superadmin(current_user) or estate_id is not None:
        query = apply_estate_filter(query, User, scope)
        count_stmt = apply_estate_filter(count_stmt, User, scope)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        predicate = or_(
            User.email.ilike(pattern),
            User.first_name.ilike(pattern),
            User.last_name.ilike(pattern),
        )
        query = query.where(predicate)
        count_stmt = count_stmt.where(predicate)

    total = int((await db.execute(count_stmt)).scalar() or 0)
    rows = (
        (await db.execute(query.order_by(User.created_at.desc()).offset(skip).limit(limit)))
        .scalars()
        .all()
    )

    return {
        "items": [_serialize_admin_user(u) for u in rows],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.patch("/users/{user_id}/status", response_model=dict)
async def update_user_status(
    request: Request,
    user_id: UUID,
    payload: AdminUserStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Any = Depends(require_roles("superadmin", "admin")),
) -> Any:
    """Activate or deactivate a user account within the caller's estate."""
    if str(current_user.id) == str(user_id) and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account",
        )

    result = await db.execute(
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    assert_same_estate(current_user, getattr(target, "estate_id", None))

    if "superadmin" in _target_role_names(target) and not is_superadmin(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a superadmin may change the status of a superadmin account",
        )

    old_active = target.is_active
    target.is_active = payload.is_active

    await AuditService.log_safe(
        db,
        action="admin.user_status_changed",
        user_id=current_user.id,
        resource_type="user",
        resource_id=str(target.id),
        old_values={"is_active": old_active},
        new_values={"is_active": payload.is_active},
        request=request,
        risk_score=0.5,
        estate_id=target.estate_id,
    )
    await db.commit()
    await db.refresh(target)

    if not payload.is_active:
        await blacklist_service.revoke_user_sessions(str(target.id))

    return {"status": "success", "user": _serialize_admin_user(target)}


@router.put("/users/{user_id}/roles", response_model=dict)
async def update_user_roles(
    request: Request,
    user_id: UUID,
    payload: AdminUserRolesUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Any = Depends(require_roles("superadmin", "admin")),
) -> Any:
    """Replace role assignments for a user with privilege-escalation guards."""
    result = await db.execute(
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    assert_same_estate(current_user, getattr(target, "estate_id", None))

    old_roles = sorted(_target_role_names(target))
    requested_roles = sorted({r.strip().lower() for r in payload.roles if r and r.strip()})
    if not requested_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one valid role must be specified",
        )

    caller_is_super = is_superadmin(current_user)
    if not caller_is_super and ("superadmin" in old_roles or "superadmin" in requested_roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a superadmin may assign or modify the superadmin role",
        )

    role_rows = (
        (await db.execute(select(Role).where(Role.name.in_(requested_roles)))).scalars().all()
    )
    found_by_name = {r.name: r for r in role_rows}
    unknown = [name for name in requested_roles if name not in found_by_name]
    if unknown:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown roles: {', '.join(unknown)}",
        )

    await db.execute(delete(UserRole).where(UserRole.user_id == target.id))
    for role_name in requested_roles:
        db.add(
            UserRole(
                user_id=target.id,
                role_id=found_by_name[role_name].id,
                assigned_by=current_user.id,
            )
        )

    await AuditService.log_safe(
        db,
        action="admin.user_roles_updated",
        user_id=current_user.id,
        resource_type="user",
        resource_id=str(target.id),
        old_values={"roles": old_roles},
        new_values={"roles": requested_roles},
        request=request,
        risk_score=0.6,
        estate_id=target.estate_id,
    )
    await db.commit()

    refreshed = (
        await db.execute(
            select(User)
            .where(User.id == target.id)
            .options(selectinload(User.roles).selectinload(UserRole.role))
            .execution_options(populate_existing=True)
        )
    ).scalar_one()

    if set(old_roles) != set(requested_roles):
        await blacklist_service.revoke_user_sessions(str(target.id))

    return {"status": "success", "user": _serialize_admin_user(refreshed)}


@router.get("/roles", response_model=dict)
async def list_roles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Any = Depends(require_roles("superadmin", "admin", "board")),
) -> Any:
    """List RBAC roles and their configured permission maps."""
    roles = (await db.execute(select(Role).order_by(Role.id.asc()))).scalars().all()
    caller_is_super = is_superadmin(current_user)
    return {
        "items": [
            {
                "id": role.id,
                "name": role.name,
                "description": role.description,
                "permissions": role.permissions or {},
                "is_system_role": role.is_system_role,
                "assignable": caller_is_super or role.name != "superadmin",
            }
            for role in roles
        ]
    }


@router.get("/estate", response_model=dict)
async def get_admin_estate_settings(
    request: Request,
    estate_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Any = Depends(require_roles("superadmin", "admin")),
) -> Any:
    """Return estate settings & branding for the administrator's active estate."""
    _ = estate_id
    scope = get_request_estate_id(request, current_user)
    if scope is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No estate resolved for this administrator",
        )
    service = EstateService(db)
    estate = await service.get_by_id(scope)
    if not estate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Estate not found")
    return {"status": "success", "estate": service.to_profile(estate).model_dump()}


@router.patch("/estate/settings", response_model=dict)
async def update_admin_estate_settings(
    request: Request,
    payload: AdminEstateSettingsUpdate,
    estate_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Any = Depends(require_roles("superadmin", "admin")),
) -> Any:
    """Update estate profile, branding, and operational settings."""
    _ = estate_id
    scope = get_request_estate_id(request, current_user)
    if scope is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No estate resolved for this administrator",
        )

    result = await db.execute(select(Estate).where(Estate.id == scope))
    estate = result.scalar_one_or_none()
    if not estate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Estate not found")

    old_snapshot = {
        "name": estate.name,
        "description": estate.description,
        "logo_url": estate.logo_url,
    }

    if payload.name is not None:
        estate.name = payload.name.strip()
    if payload.description is not None:
        estate.description = payload.description.strip()
    if payload.logo_url is not None:
        estate.logo_url = payload.logo_url.strip() or None

    branding = dict(estate.branding or {})
    if payload.display_name is not None:
        branding["display_name"] = payload.display_name.strip()
    if payload.tagline is not None:
        branding["tagline"] = payload.tagline.strip()
    if payload.logo_url is not None:
        branding["logo_url"] = estate.logo_url
    estate.branding = branding

    est_settings = dict(estate.settings or {})
    if payload.settings_finance is not None:
        est_settings["finance"] = payload.settings_finance
    if payload.settings_roles is not None:
        est_settings["roles"] = payload.settings_roles
    estate.settings = est_settings

    await AuditService.log_safe(
        db,
        action="admin.estate_settings_updated",
        user_id=current_user.id,
        resource_type="estate",
        resource_id=str(estate.id),
        old_values=old_snapshot,
        new_values={"name": estate.name, "description": estate.description},
        request=request,
        estate_id=estate.id,
    )
    await db.commit()
    await db.refresh(estate)

    service = EstateService(db)
    return {"status": "success", "estate": service.to_profile(estate).model_dump()}
