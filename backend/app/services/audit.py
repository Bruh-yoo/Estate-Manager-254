import hashlib
import json
from collections.abc import Sequence
from typing import Any
from uuid import UUID

import structlog
from fastapi import Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.limiter import get_client_ip
from app.db.session import get_rls_estate_id
from app.models.audit import AuditLog
from app.models.user import User

logger = structlog.get_logger()

_SENSITIVE_AUDIT_KEYS = frozenset(
    {
        "password",
        "new_password",
        "current_password",
        "password_hash",
        "mfa_secret",
        "pending_mfa_secret",
        "secret",
        "token",
        "access_token",
        "refresh_token",
        "mfa_token",
        "backup_codes",
        "api_key",
        "kra_pin",
        "id_number",
    }
)


def _redact_payload(value: Any) -> Any:
    """Recursively mask sensitive credential/PII fields before audit persistence."""
    if isinstance(value, dict):
        return {
            k: ("[REDACTED]" if str(k).lower() in _SENSITIVE_AUDIT_KEYS else _redact_payload(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_redact_payload(item) for item in value]
    return value


def _compute_entry_hash(
    *,
    previous_hash: str,
    action: str,
    user_id: UUID | None,
    resource_type: str | None,
    resource_id: str | None,
    old_values: dict | None,
    new_values: dict | None,
    ip_address: str | None,
    request_id: str | None,
) -> str:
    canonical = json.dumps(
        {
            "previous_hash": previous_hash,
            "action": action,
            "user_id": str(user_id) if user_id else None,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "old_values": old_values,
            "new_values": new_values,
            "ip_address": ip_address,
            "request_id": request_id,
        },
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class AuditService:
    """Service for managing tamper-evident, PII-redacted audit logs."""

    GENESIS_HASH = "0" * 64

    @staticmethod
    async def log_action(
        db: AsyncSession,
        action: str,
        user_id: UUID | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        old_values: dict | None = None,
        new_values: dict | None = None,
        request: Request | None = None,
        risk_score: float = 0.0,
        estate_id: int | None = None,
    ) -> AuditLog:
        """Log a user or system action with PII redaction and SHA-256 hash chaining."""

        ip_address = None
        user_agent = None
        request_id = None

        if request:
            ip_address = get_client_ip(request)
            raw_ua = request.headers.get("user-agent")
            user_agent = raw_ua[:500] if raw_ua else None
            request_id = getattr(request.state, "request_id", None)

        safe_old = _redact_payload(old_values) if old_values is not None else None
        safe_new = _redact_payload(new_values) if new_values is not None else None

        resolved_estate_id = estate_id if estate_id is not None else get_rls_estate_id()
        if resolved_estate_id is None and user_id is not None:
            try:
                est_res = await db.execute(
                    select(User.estate_id).where(User.id == user_id)
                )
                resolved_estate_id = est_res.scalar_one_or_none()
            except Exception:
                resolved_estate_id = None

        previous_hash = AuditService.GENESIS_HASH
        try:
            prev_result = await db.execute(
                select(AuditLog.entry_hash)
                .where(AuditLog.entry_hash.is_not(None))
                .order_by(desc(AuditLog.id))
                .limit(1)
            )
            latest_hash = prev_result.scalar_one_or_none()
            if latest_hash:
                previous_hash = str(latest_hash)
        except Exception:
            previous_hash = AuditService.GENESIS_HASH

        entry_hash = _compute_entry_hash(
            previous_hash=previous_hash,
            action=action,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            old_values=safe_old,
            new_values=safe_new,
            ip_address=ip_address,
            request_id=request_id,
        )

        log = AuditLog(
            user_id=user_id,
            estate_id=resolved_estate_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            old_values=safe_old,
            new_values=safe_new,
            ip_address=ip_address,
            user_agent=user_agent,
            request_id=request_id,
            risk_score=risk_score,
            previous_hash=previous_hash,
            entry_hash=entry_hash,
        )

        db.add(log)
        # We flush but don't commit here, allowing the caller to manage the transaction
        await db.flush()
        return log

    @staticmethod
    async def log_safe(
        db: AsyncSession,
        action: str,
        user_id: UUID | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        old_values: dict | None = None,
        new_values: dict | None = None,
        request: Request | None = None,
        risk_score: float = 0.0,
        estate_id: int | None = None,
    ) -> None:
        """Best-effort audit wrapper that never aborts the caller transaction on mock/minimal DBs."""
        try:
            await AuditService.log_action(
                db=db,
                action=action,
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                old_values=old_values,
                new_values=new_values,
                request=request,
                risk_score=risk_score,
                estate_id=estate_id,
            )
        except Exception as exc:
            logger.error(
                "audit_write_failed",
                action=action,
                resource_type=resource_type,
                error=type(exc).__name__,
            )

    @staticmethod
    def verify_entries_integrity(entries: Sequence[AuditLog]) -> bool:
        """Verify per-row SHA-256 entry digests for a filtered/tenant-scoped slice."""
        for entry in entries:
            if not entry.entry_hash:
                continue
            recomputed = _compute_entry_hash(
                previous_hash=entry.previous_hash or AuditService.GENESIS_HASH,
                action=entry.action,
                user_id=entry.user_id,
                resource_type=entry.resource_type,
                resource_id=entry.resource_id,
                old_values=entry.old_values,
                new_values=entry.new_values,
                ip_address=entry.ip_address,
                request_id=entry.request_id,
            )
            if recomputed != entry.entry_hash:
                return False
        return True

    @staticmethod
    def verify_chain(entries: Sequence[AuditLog]) -> bool:
        """Verify cryptographic hash chain integrity across ordered AuditLog rows."""
        expected_prev = AuditService.GENESIS_HASH
        for entry in entries:
            if not entry.entry_hash:
                continue
            if entry.previous_hash != expected_prev:
                return False
            recomputed = _compute_entry_hash(
                previous_hash=entry.previous_hash or AuditService.GENESIS_HASH,
                action=entry.action,
                user_id=entry.user_id,
                resource_type=entry.resource_type,
                resource_id=entry.resource_id,
                old_values=entry.old_values,
                new_values=entry.new_values,
                ip_address=entry.ip_address,
                request_id=entry.request_id,
            )
            if recomputed != entry.entry_hash:
                return False
            expected_prev = entry.entry_hash
        return True
