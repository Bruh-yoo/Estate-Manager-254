"""Integration and unit tests for Admin endpoints, tenant-scoped Audit logs, RLS GUC, and tasks."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, get_password_hash
from app.db.session import apply_rls_estate_context, set_rls_estate_id
from app.models.communications import CommunicationsMessage
from app.models.estate import Estate
from app.models.user import Role, User, UserRole
from app.services.audit import AuditService
from app.services.mfa_state import mfa_state_service
from app.services.tasks import _dispatch_communication_message


async def _ensure_roles(db: AsyncSession, names: list[str]) -> dict[str, Role]:
    roles: dict[str, Role] = {}
    for name in names:
        res = await db.execute(select(Role).where(Role.name == name))
        role = res.scalar_one_or_none()
        if role is None:
            role = Role(
                name=name,
                description=f"{name} role",
                permissions={},
                is_system_role=True,
            )
            db.add(role)
            await db.flush()
        roles[name] = role
    return roles


async def _make_user_with_token(
    db: AsyncSession,
    *,
    role_name: str,
    estate_id: int | None,
    mfa_verified: bool = True,
) -> tuple[User, dict[str, str]]:
    roles = await _ensure_roles(db, [role_name])
    user = User(
        email=f"{role_name}-{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("StrongPass!123"),
        first_name=role_name.capitalize(),
        last_name="Tester",
        is_active=True,
        is_verified=True,
        estate_id=estate_id,
    )
    db.add(user)
    await db.flush()
    db.add(UserRole(user_id=user.id, role_id=roles[role_name].id))
    await db.commit()
    await db.refresh(user)

    token = create_access_token(
        subject=str(user.id),
        mfa_authenticated=mfa_verified,
    )
    from app.core.security import decode_token

    payload = decode_token(token)
    jti = payload.get("jti")
    if mfa_verified and jti:
        await mfa_state_service.set_mfa_state(jti, str(user.id), ttl=300)

    return user, {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_rls_context_sets_and_persists_across_commit(db: AsyncSession) -> None:
    """apply_rls_estate_context sets Postgres GUC across commit boundaries."""
    bind = db.get_bind()
    if bind is None or bind.dialect.name != "postgresql":
        pytest.skip("Postgres-only RLS GUC verification")

    await apply_rls_estate_context(db, 42)
    try:
        current = (
            await db.execute(text("SELECT current_setting('app.current_estate_id', true)"))
        ).scalar_one()
        assert current == "42"

        await db.commit()
        after_commit = (
            await db.execute(text("SELECT current_setting('app.current_estate_id', true)"))
        ).scalar_one()
        assert after_commit == "42"
    finally:
        set_rls_estate_id(None)


@pytest.mark.asyncio
async def test_admin_users_roles_and_estate_settings_isolated(
    client: AsyncClient, db: AsyncSession
) -> None:
    """Admin endpoints enforce tenant isolation, role escalation checks, and audit logging."""
    estate_a = Estate(name="Alpha Estate", code=f"ALPHA_{uuid.uuid4().hex[:6]}")
    estate_b = Estate(name="Beta Estate", code=f"BETA_{uuid.uuid4().hex[:6]}")
    db.add_all([estate_a, estate_b])
    await db.flush()

    await _ensure_roles(db, ["superadmin", "admin", "finance", "member"])
    admin_a, headers_a = await _make_user_with_token(db, role_name="admin", estate_id=estate_a.id)
    member_a, _ = await _make_user_with_token(
        db, role_name="member", estate_id=estate_a.id, mfa_verified=False
    )
    member_b, _ = await _make_user_with_token(
        db, role_name="member", estate_id=estate_b.id, mfa_verified=False
    )

    # Admin A sees only Estate A users
    list_res = await client.get("/api/v1/admin/users", headers=headers_a)
    assert list_res.status_code == 200
    ids = {u["id"] for u in list_res.json()["items"]}
    assert str(admin_a.id) in ids
    assert str(member_a.id) in ids
    assert str(member_b.id) not in ids

    # Self-deactivation blocked
    self_deact = await client.patch(
        f"/api/v1/admin/users/{admin_a.id}/status",
        json={"is_active": False},
        headers=headers_a,
    )
    assert self_deact.status_code == 400

    # Cross-estate modification blocked
    cross_res = await client.patch(
        f"/api/v1/admin/users/{member_b.id}/status",
        json={"is_active": False},
        headers=headers_a,
    )
    assert cross_res.status_code == 403

    # Non-superadmin cannot escalate to superadmin
    escalate_res = await client.put(
        f"/api/v1/admin/users/{member_a.id}/roles",
        json={"roles": ["superadmin"]},
        headers=headers_a,
    )
    assert escalate_res.status_code == 403

    # Unknown roles rejected
    unknown_role_res = await client.put(
        f"/api/v1/admin/users/{member_a.id}/roles",
        json={"roles": ["nonexistent_role"]},
        headers=headers_a,
    )
    assert unknown_role_res.status_code == 400

    # Valid role update succeeds and writes tenant-scoped audit log
    role_ok = await client.put(
        f"/api/v1/admin/users/{member_a.id}/roles",
        json={"roles": ["finance"]},
        headers=headers_a,
    )
    assert role_ok.status_code == 200
    assert role_ok.json()["user"]["roles"] == ["finance"]

    # Roles listing marks superadmin non-assignable for estate admin
    roles_res = await client.get("/api/v1/admin/roles", headers=headers_a)
    assert roles_res.status_code == 200
    role_map = {r["name"]: r for r in roles_res.json()["items"]}
    assert role_map["superadmin"]["assignable"] is False
    assert role_map["finance"]["assignable"] is True

    # Invalid logo URL scheme rejected
    bad_logo = await client.patch(
        "/api/v1/admin/estate/settings",
        json={"logo_url": "javascript:alert(1)"},
        headers=headers_a,
    )
    assert bad_logo.status_code == 422

    # Valid estate settings update succeeds
    good_update = await client.patch(
        "/api/v1/admin/estate/settings",
        json={
            "name": "Alpha Premier Estate",
            "display_name": "Alpha Premier",
            "tagline": "Modern Living",
            "logo_url": "https://cdn.example.com/logo.png",
        },
        headers=headers_a,
    )
    assert good_update.status_code == 200
    assert good_update.json()["estate"]["name"] == "Alpha Premier Estate"

    # Admin A can inspect and verify Estate A audit logs cleanly
    audit_res = await client.get("/api/v1/audit/logs", headers=headers_a)
    assert audit_res.status_code == 200
    actions = [item["action"] for item in audit_res.json()["items"]]
    assert "admin.user_roles_updated" in actions
    assert "admin.estate_settings_updated" in actions

    verify_res = await client.get("/api/v1/audit/verify-chain", headers=headers_a)
    assert verify_res.status_code == 200
    assert verify_res.json()["valid"] is True
    assert verify_res.json()["verification_mode"] == "estate_digest"

    # Estate A admin cannot query Estate B audit logs
    cross_audit = await client.get(
        f"/api/v1/audit/logs?estate_id={estate_b.id}",
        headers=headers_a,
    )
    assert cross_audit.status_code == 403


@pytest.mark.asyncio
async def test_audit_verify_entries_integrity_detects_tampering(
    db: AsyncSession,
) -> None:
    """Tenant-scoped entry digest verification catches payload edits."""
    estate = Estate(name="Audit Check", code=f"AUD_{uuid.uuid4().hex[:6]}")
    db.add(estate)
    await db.flush()

    e = await AuditService.log_action(
        db,
        action="estate.test_event",
        resource_type="estate",
        resource_id=str(estate.id),
        new_values={"status": "clean"},
        estate_id=estate.id,
    )
    await db.commit()
    assert e.estate_id == estate.id
    assert AuditService.verify_entries_integrity([e]) is True

    tampered = SimpleNamespace(
        action=e.action,
        user_id=e.user_id,
        resource_type=e.resource_type,
        resource_id=e.resource_id,
        old_values=e.old_values,
        new_values={"status": "tampered"},
        ip_address=e.ip_address,
        request_id=e.request_id,
        previous_hash=e.previous_hash,
        entry_hash=e.entry_hash,
    )
    assert AuditService.verify_entries_integrity([tampered]) is False


@pytest.mark.asyncio
async def test_ready_closes_redis_on_ping_failure(client: AsyncClient) -> None:
    """/ready closes Redis connection cleanly even when ping() raises."""
    fake_redis = AsyncMock()
    fake_redis.ping = AsyncMock(side_effect=RuntimeError("redis down"))
    fake_redis.close = AsyncMock()

    with patch("app.main.aioredis.from_url", return_value=fake_redis):
        res = await client.get("/ready")

    assert res.status_code == 503
    assert res.json()["checks"]["redis"] == "unavailable"
    fake_redis.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_dispatch_communication_message_handles_channels() -> None:
    """Celery async worker helper updates message state across error and success paths."""
    fake_session = AsyncMock()
    fake_ctx = MagicMock()
    fake_ctx.__aenter__ = AsyncMock(return_value=fake_session)
    fake_ctx.__aexit__ = AsyncMock(return_value=None)
    fake_factory = MagicMock(return_value=fake_ctx)

    # 1. Missing message
    fake_session.get = AsyncMock(return_value=None)
    with patch("app.services.tasks._get_session_factory", return_value=fake_factory):
        res_missing = await _dispatch_communication_message(999)
    assert res_missing["success"] is False

    # 2. in_app delivery marks sent
    msg = CommunicationsMessage(
        id=1,
        recipient_id=uuid.uuid4(),
        channel="in_app",
        message_type="notice",
        content="Gate notice",
        status="queued",
        retry_count=0,
    )
    recipient = SimpleNamespace(
        id=msg.recipient_id, email="user@example.com", phone="+254700000000"
    )
    fake_session.get = AsyncMock(side_effect=[msg, recipient])
    with patch("app.services.tasks._get_session_factory", return_value=fake_factory):
        res_sent = await _dispatch_communication_message(1)
    assert res_sent["success"] is True
    assert msg.status == "sent"
    assert msg.retry_count == 1
    assert isinstance(msg.sent_at, datetime)
    assert msg.sent_at.tzinfo == UTC


def test_config_forbids_skip_mfa_in_production() -> None:
    """Production/staging config rejects SKIP_PRIVILEGED_MFA_ENROLLMENT=True."""
    from app.core.config import Settings

    with pytest.raises(ValueError, match="SKIP_PRIVILEGED_MFA_ENROLLMENT"):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            DEBUG=False,
            SECRET_KEY="x" * 40,
            JWT_SECRET_KEY="y" * 40,
            JWT_PRIVATE_KEY="dummy-priv",
            JWT_PUBLIC_KEY="dummy-pub",
            POSTGRES_PASSWORD="strong-pg-password",
            SKIP_PRIVILEGED_MFA_ENROLLMENT=True,
        )


@pytest.mark.asyncio
async def test_fail_closed_rls_enforced_for_non_owner_and_owner_roles(db: AsyncSession) -> None:
    """Fail-closed RLS hides all rows (including NULL estate_id) without context and under FORCE RLS."""
    bind = db.get_bind()
    if bind is None or bind.dialect.name != "postgresql":
        pytest.skip("Postgres-only fail-closed RLS verification")

    from app.db.session import apply_rls_bypass, set_rls_bypass
    from app.models.member import Member

    estate_a = Estate(name="RLS Estate A", code=f"RLSA_{uuid.uuid4().hex[:6]}")
    estate_b = Estate(name="RLS Estate B", code=f"RLSB_{uuid.uuid4().hex[:6]}")
    db.add_all([estate_a, estate_b])
    await db.flush()

    user_a = User(
        id=uuid.uuid4(),
        email=f"rls_a_{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("StrongPass!123"),
        first_name="A",
        last_name="Member",
        estate_id=estate_a.id,
    )
    user_b = User(
        id=uuid.uuid4(),
        email=f"rls_b_{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("StrongPass!123"),
        first_name="B",
        last_name="Member",
        estate_id=estate_b.id,
    )
    user_null = User(
        id=uuid.uuid4(),
        email=f"rls_null_{uuid.uuid4().hex[:6]}@example.com",
        password_hash=get_password_hash("StrongPass!123"),
        first_name="Null",
        last_name="Member",
        estate_id=None,
    )
    db.add_all([user_a, user_b, user_null])
    await db.flush()

    db.add_all(
        [
            Member(id=user_a.id, member_number=f"MA-{uuid.uuid4().hex[:6]}", estate_id=estate_a.id),
            Member(id=user_b.id, member_number=f"MB-{uuid.uuid4().hex[:6]}", estate_id=estate_b.id),
            Member(id=user_null.id, member_number=f"MN-{uuid.uuid4().hex[:6]}", estate_id=None),
        ]
    )
    eid_a, eid_b = estate_a.id, estate_b.id
    uid_a, uid_b, uid_null = user_a.id, user_b.id, user_null.id
    await db.commit()

    # Apply migration 018 fail-closed RLS + FORCE RLS in transaction-scoped setup
    await db.execute(
        text(
            """
            CREATE OR REPLACE FUNCTION app_current_estate_id()
            RETURNS integer AS $$
            DECLARE raw_val text;
            BEGIN
                raw_val := current_setting('app.current_estate_id', true);
                IF raw_val IS NULL OR raw_val = '' THEN RETURN NULL; END IF;
                RETURN raw_val::integer;
            EXCEPTION WHEN invalid_text_representation THEN RETURN NULL;
            END;
            $$ LANGUAGE plpgsql STABLE;
            """
        )
    )
    await db.execute(
        text(
            """
            CREATE OR REPLACE FUNCTION app_rls_bypass()
            RETURNS boolean AS $$
            BEGIN
                RETURN COALESCE(current_setting('app.rls_bypass', true), '') = 'on';
            END;
            $$ LANGUAGE plpgsql STABLE;
            """
        )
    )
    await db.execute(text("ALTER TABLE members ENABLE ROW LEVEL SECURITY"))
    await db.execute(text("ALTER TABLE members FORCE ROW LEVEL SECURITY"))
    await db.execute(text("DROP POLICY IF EXISTS p_members_estate_isolation ON members"))
    await db.execute(
        text(
            """
            CREATE POLICY p_members_estate_isolation ON members
            USING (
                app_rls_bypass()
                OR (
                    app_current_estate_id() IS NOT NULL
                    AND estate_id = app_current_estate_id()
                )
            )
            WITH CHECK (
                app_rls_bypass()
                OR (
                    app_current_estate_id() IS NOT NULL
                    AND estate_id = app_current_estate_id()
                )
            )
            """
        )
    )
    await db.commit()

    try:
        await db.execute(
            text(
                """
                DO $$
                BEGIN
                    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'estate_rls_test_reader') THEN
                        CREATE ROLE estate_rls_test_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
                    END IF;
                END $$;
                """
            )
        )
        await db.execute(text("GRANT USAGE ON SCHEMA public TO estate_rls_test_reader"))
        await db.execute(text("GRANT SELECT ON members TO estate_rls_test_reader"))
        await db.commit()

        # 1. Fail-closed with NO context as non-superuser runtime role (NULL rows hidden too)
        await apply_rls_estate_context(db, None)
        await db.execute(text("SET LOCAL ROLE estate_rls_test_reader"))
        no_ctx_rows = (await db.execute(text("SELECT id FROM members"))).scalars().all()
        assert no_ctx_rows == []
        await db.rollback()

        # 2. Scoped to Estate A sees ONLY Estate A (B and NULL hidden)
        await apply_rls_estate_context(db, eid_a)
        await db.execute(text("SET LOCAL ROLE estate_rls_test_reader"))
        non_owner_a = (await db.execute(text("SELECT id FROM members"))).scalars().all()
        assert set(non_owner_a) == {uid_a}

        # Clearing context within the transaction immediately fails closed again
        await db.execute(text("SELECT set_config('app.current_estate_id', '', true)"))
        non_owner_empty = (await db.execute(text("SELECT id FROM members"))).scalars().all()
        assert non_owner_empty == []
        await db.rollback()

        # 3. FORCE ROW LEVEL SECURITY also enforces isolation on a non-superuser table owner
        is_super = (
            await db.execute(
                text("SELECT rolsuper FROM pg_roles WHERE rolname = current_user")
            )
        ).scalar_one()
        if not is_super:
            await apply_rls_estate_context(db, None)
            owner_empty = (await db.execute(text("SELECT id FROM members"))).scalars().all()
            assert owner_empty == []
            await apply_rls_estate_context(db, eid_b)
            owner_b = (await db.execute(text("SELECT id FROM members"))).scalars().all()
            assert set(owner_b) == {uid_b}
            await db.rollback()

        # 4. Explicit superadmin bypass sees all rows
        await apply_rls_bypass(db, True)
        await db.execute(text("SET LOCAL ROLE estate_rls_test_reader"))
        all_rows = (await db.execute(text("SELECT id FROM members"))).scalars().all()
        assert {uid_a, uid_b, uid_null}.issubset(set(all_rows))
    finally:
        set_rls_estate_id(None)
        set_rls_bypass(False)
        await db.rollback()
        await db.execute(text("DROP POLICY IF EXISTS p_members_estate_isolation ON members"))
        await db.execute(text("ALTER TABLE members NO FORCE ROW LEVEL SECURITY"))
        await db.execute(text("ALTER TABLE members DISABLE ROW LEVEL SECURITY"))
        await db.commit()
