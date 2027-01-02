import hashlib
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from fastapi import Request
from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.limiter import get_client_ip
from app.db.session import get_rls_estate_id
from app.models.audit import AuditChainHead, AuditLog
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


def _compute_entry_hash_v2(
    *,
    audit_id: int,
    chain_scope: str,
    chain_scope_id: str,
    previous_hash: str,
    user_id: UUID | None,
    estate_id: int | None,
    action: str,
    resource_type: str | None,
    resource_id: str | None,
    old_values: dict | None,
    new_values: dict | None,
    ip_address: str | None,
    user_agent: str | None,
    session_id: str | None,
    request_id: str | None,
    correlation_id: str | None,
    risk_score: float,
    created_at: datetime,
) -> str:
    """Canonicalize a v2 audit entry with stable field names and UTC timestamp."""
    canonical = json.dumps(
        {
            "canonicalization_version": 2,
            "audit_id": audit_id,
            "chain_scope": chain_scope,
            "chain_scope_id": chain_scope_id,
            "previous_hash": previous_hash,
            "user_id": str(user_id) if user_id else None,
            "estate_id": estate_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "old_values": old_values,
            "new_values": new_values,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "session_id": session_id,
            "request_id": request_id,
            "correlation_id": correlation_id,
            "risk_score": format(float(risk_score), ".15g"),
            "created_at": created_at.astimezone(UTC).isoformat(timespec="microseconds"),
        },
        sort_keys=True,
        ensure_ascii=False,
        default=str,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def _allocate_audit_id(db: AsyncSession) -> int:
    bind = db.get_bind()
    dialect_name = bind.dialect.name if bind is not None else ""
    if dialect_name == "postgresql":
        result = await db.execute(
            text("SELECT nextval(pg_get_serial_sequence('audit_logs', 'id'))")
        )
        return int(result.scalar_one())
    if dialect_name == "sqlite":
        result = await db.execute(text("SELECT COALESCE(MAX(id), 0) + 1 FROM audit_logs"))
        return int(result.scalar_one())
    raise RuntimeError("Audit v2 chains require PostgreSQL or SQLite")


async def _lock_audit_chain_head(db: AsyncSession, scope: str, scope_id: str) -> AuditChainHead:
    await db.execute(
        insert(AuditChainHead)
        .values(
            chain_scope=scope,
            chain_scope_id=scope_id,
            latest_entry_hash=AuditService.GENESIS_HASH,
            latest_audit_id=None,
            hash_version=2,
        )
        .on_conflict_do_nothing()
    )

    query = select(AuditChainHead).where(
        AuditChainHead.chain_scope == scope,
        AuditChainHead.chain_scope_id == scope_id,
    )
    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        query = query.with_for_update()

    result = await db.execute(query)
    return result.scalar_one()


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
                est_res = await db.execute(select(User.estate_id).where(User.id == user_id))
                resolved_estate_id = est_res.scalar_one_or_none()
            except Exception:
                resolved_estate_id = None

        chain_scope = "estate" if resolved_estate_id is not None else "global"
        chain_scope_id = str(resolved_estate_id) if resolved_estate_id is not None else "0"

        head = await _lock_audit_chain_head(db, chain_scope, chain_scope_id)
        previous_hash = str(head.latest_entry_hash)

        correlation_id = None
        session_id = None
        if request:
            correlation_id = getattr(request.state, "correlation_id", None)
            session_id = getattr(request.state, "session_id", None)

        audit_id = await _allocate_audit_id(db)
        created_at = datetime.now(UTC)
        entry_hash = _compute_entry_hash_v2(
            audit_id=audit_id,
            chain_scope=chain_scope,
            chain_scope_id=chain_scope_id,
            previous_hash=previous_hash,
            user_id=user_id,
            estate_id=resolved_estate_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            old_values=safe_old,
            new_values=safe_new,
            ip_address=ip_address,
            user_agent=user_agent,
            session_id=session_id,
            request_id=request_id,
            correlation_id=correlation_id,
            risk_score=risk_score,
            created_at=created_at,
        )

        log = AuditLog(
            id=audit_id,
            user_id=user_id,
            estate_id=resolved_estate_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            old_values=safe_old,
            new_values=safe_new,
            ip_address=ip_address,
            user_agent=user_agent,
            session_id=session_id,
            request_id=request_id,
            correlation_id=correlation_id,
            risk_score=risk_score,
            previous_hash=previous_hash,
            entry_hash=entry_hash,
            hash_version=2,
            chain_scope=chain_scope,
            chain_scope_id=chain_scope_id,
            created_at=created_at,
        )

        db.add(log)
        await db.flush()

        head.latest_entry_hash = entry_hash
        head.latest_audit_id = audit_id
        head.updated_at = datetime.now(UTC)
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
        """Log a best-effort audit event without aborting the caller transaction."""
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

    @staticmethod
    def verify_v2_chain(entries: Sequence[AuditLog]) -> dict[str, object]:
        """Return detailed v2 verification status; legacy rows are reported separately."""
        if not entries:
            return {"status": "empty", "valid": True, "legacy_count": 0}

        legacy_count = sum(1 for entry in entries if entry.hash_version != 2)
        previous_by_scope: dict[tuple[str, str], str] = {}
        mismatches: list[int] = []

        for entry in entries:
            if entry.hash_version != 2:
                continue
            if not entry.entry_hash or not entry.chain_scope or entry.chain_scope_id is None:
                mismatches.append(entry.id)
                continue

            scope_key = (entry.chain_scope, entry.chain_scope_id)
            expected_previous = previous_by_scope.get(scope_key, AuditService.GENESIS_HASH)
            if entry.previous_hash != expected_previous:
                mismatches.append(entry.id)
                continue

            recomputed = _compute_entry_hash_v2(
                audit_id=entry.id,
                chain_scope=entry.chain_scope,
                chain_scope_id=entry.chain_scope_id,
                previous_hash=entry.previous_hash or AuditService.GENESIS_HASH,
                user_id=entry.user_id,
                estate_id=entry.estate_id,
                action=entry.action,
                resource_type=entry.resource_type,
                resource_id=entry.resource_id,
                old_values=entry.old_values,
                new_values=entry.new_values,
                ip_address=entry.ip_address,
                user_agent=entry.user_agent,
                session_id=entry.session_id,
                request_id=entry.request_id,
                correlation_id=entry.correlation_id,
                risk_score=entry.risk_score,
                created_at=entry.created_at,
            )
            if recomputed != entry.entry_hash:
                mismatches.append(entry.id)
                continue
            previous_by_scope[scope_key] = entry.entry_hash

        return {
            "status": "verified" if not mismatches else "tampered_or_broken",
            "valid": not mismatches,
            "legacy_count": legacy_count,
            "mismatched_audit_ids": mismatches,
        }
