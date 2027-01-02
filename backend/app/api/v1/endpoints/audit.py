"""Audit log inspection and cryptographic chain verification endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    apply_estate_filter,
    get_current_user,
    get_request_estate_id,
    is_superadmin,
    require_roles,
)
from app.db.session import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.services.audit import AuditService

router = APIRouter()


@router.get("/logs", response_model=dict)
async def list_audit_logs(
    request: Request,
    action: str | None = Query(None, max_length=100),
    resource_type: str | None = Query(None, max_length=50),
    estate_id: int | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Any = Depends(require_roles("superadmin", "admin", "board")),
) -> Any:
    """List redacted, tamper-evident audit log entries (tenant-scoped)."""
    scope = get_request_estate_id(request, current_user)
    query = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))

    # Non-superadmins are fail-closed to their own estate; superadmins only filter when requested.
    if not is_superadmin(current_user) or estate_id is not None:
        query = apply_estate_filter(query, AuditLog, scope)
        count_stmt = apply_estate_filter(count_stmt, AuditLog, scope)

    if action:
        query = query.where(AuditLog.action == action)
        count_stmt = count_stmt.where(AuditLog.action == action)
    if resource_type:
        query = query.where(AuditLog.resource_type == resource_type)
        count_stmt = count_stmt.where(AuditLog.resource_type == resource_type)

    total = int((await db.execute(count_stmt)).scalar() or 0)
    rows = (
        (await db.execute(query.order_by(desc(AuditLog.id)).offset(skip).limit(limit)))
        .scalars()
        .all()
    )

    return {
        "items": [
            {
                "id": row.id,
                "user_id": str(row.user_id) if row.user_id else None,
                "estate_id": row.estate_id,
                "action": row.action,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "old_values": row.old_values,
                "new_values": row.new_values,
                "ip_address": row.ip_address,
                "request_id": row.request_id,
                "risk_score": row.risk_score,
                "previous_hash": row.previous_hash,
                "entry_hash": row.entry_hash,
                "hash_version": getattr(row, "hash_version", None),
                "chain_scope": getattr(row, "chain_scope", None),
                "chain_scope_id": getattr(row, "chain_scope_id", None),
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/verify-chain", response_model=dict)
async def verify_audit_chain(
    request: Request,
    estate_id: int | None = None,
    limit: int = Query(5000, ge=1, le=50000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: Any = Depends(require_roles("superadmin", "admin")),
) -> Any:
    """Verify SHA-256 hash chain integrity across stored AuditLog rows."""
    scope = get_request_estate_id(request, current_user)
    is_global_check = is_superadmin(current_user) and estate_id is None

    query = select(AuditLog).order_by(AuditLog.id.asc()).limit(limit)
    if not is_global_check:
        query = apply_estate_filter(query, AuditLog, scope)

    rows = (await db.execute(query)).scalars().all()

    verification = AuditService.verify_v2_chain(rows)
    if is_global_check:
        mode = "global_v2_chain"
    else:
        mode = "estate_v2_chain"

    return {
        "valid": verification["valid"],
        "status": verification["status"],
        "verification_mode": mode,
        "entries_checked": len(rows),
        "legacy_entries": verification["legacy_count"],
        "mismatched_audit_ids": verification["mismatched_audit_ids"],
        "genesis_hash": AuditService.GENESIS_HASH,
    }
