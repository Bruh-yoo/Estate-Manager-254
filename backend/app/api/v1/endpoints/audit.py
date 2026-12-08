"""Audit log inspection and cryptographic chain verification endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.db.session import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.services.audit import AuditService

router = APIRouter()


@router.get("/logs", response_model=dict)
async def list_audit_logs(
    action: Optional[str] = Query(None, max_length=100),
    resource_type: Optional[str] = Query(None, max_length=50),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("superadmin", "admin", "board")),
) -> Any:
    """List redacted, tamper-evident audit log entries."""
    query = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if action:
        query = query.where(AuditLog.action == action)
        count_stmt = count_stmt.where(AuditLog.action == action)
    if resource_type:
        query = query.where(AuditLog.resource_type == resource_type)
        count_stmt = count_stmt.where(AuditLog.resource_type == resource_type)

    total = int((await db.execute(count_stmt)).scalar() or 0)
    rows = (
        await db.execute(query.order_by(desc(AuditLog.id)).offset(skip).limit(limit))
    ).scalars().all()

    return {
        "items": [
            {
                "id": row.id,
                "user_id": str(row.user_id) if row.user_id else None,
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
    limit: int = Query(5000, ge=1, le=50000),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("superadmin", "admin")),
) -> Any:
    """Verify SHA-256 hash chain integrity across stored AuditLog rows."""
    rows = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.entry_hash.is_not(None))
            .order_by(AuditLog.id.asc())
            .limit(limit)
        )
    ).scalars().all()

    valid = AuditService.verify_chain(rows)
    return {
        "valid": valid,
        "entries_checked": len(rows),
        "genesis_hash": AuditService.GENESIS_HASH,
    }
