"""Unit tests for security hardening fixes (config, CSRF, token types, middleware, uploads)."""

from __future__ import annotations

import io
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from starlette.types import Message

from app.core.config import Settings
from app.core.deps import get_request_estate_id
from app.core.middleware import MAX_REQUEST_SIZE, EstateCoreMiddleware
from app.core.security import assert_token_type, is_csrf_valid
from app.excel.service import TabularImportService


def test_config_rejects_symmetric_jwt_algorithm() -> None:
    with pytest.raises(ValueError, match="Insecure JWT_ALGORITHM"):
        Settings(JWT_ALGORITHM="HS256", ENVIRONMENT="development")


def test_config_rejects_wildcard_cors_with_credentials() -> None:
    with pytest.raises(ValueError, match="BACKEND_CORS_ORIGINS"):
        Settings(BACKEND_CORS_ORIGINS=["*"], ENVIRONMENT="development")


def test_config_requires_keys_and_secret_in_staging() -> None:
    with pytest.raises(ValueError, match="JWT_PRIVATE_KEY"):
        Settings(
            _env_file=None,
            ENVIRONMENT="staging",
            POSTGRES_PASSWORD="strong-staging-password",
            SECRET_KEY="x" * 32,
            JWT_SECRET_KEY="y" * 32,
            JWT_PRIVATE_KEY="",
            JWT_PUBLIC_KEY="",
        )


def test_assert_token_type_rejects_missing_type_claim() -> None:
    with pytest.raises(HTTPException) as exc:
        assert_token_type({"sub": "user-1"}, "access")
    assert exc.value.status_code == 401


def test_csrf_validation_for_cookie_mutations() -> None:
    # Cookie-authenticated POST without X-CSRF-Token must fail
    assert not is_csrf_valid(
        method="POST",
        path="/api/v1/payments",
        authorization_header=None,
        cookies={"access_token": "jwt.tok.sig", "csrf_token": "abc123"},
        csrf_header=None,
    )
    # Mismatched token must fail
    assert not is_csrf_valid(
        method="POST",
        path="/api/v1/payments",
        authorization_header=None,
        cookies={"access_token": "jwt.tok.sig", "csrf_token": "abc123"},
        csrf_header="wrong",
    )
    # Matching double-submit token succeeds
    assert is_csrf_valid(
        method="POST",
        path="/api/v1/payments",
        authorization_header=None,
        cookies={"access_token": "jwt.tok.sig", "csrf_token": "abc123"},
        csrf_header="abc123",
    )
    # Explicit Bearer header is immune to ambient cookie CSRF
    assert is_csrf_valid(
        method="POST",
        path="/api/v1/payments",
        authorization_header="Bearer jwt.tok.sig",
        cookies={"access_token": "jwt.tok.sig"},
        csrf_header=None,
    )
    # Safe GET requests do not require CSRF header
    assert is_csrf_valid(
        method="GET",
        path="/api/v1/payments",
        authorization_header=None,
        cookies={"access_token": "jwt.tok.sig"},
        csrf_header=None,
    )


def test_get_request_estate_id_rejects_foreign_when_caller_unscoped() -> None:
    req = SimpleNamespace(query_params={"estate_id": "2"})
    user = SimpleNamespace(estate_id=None, member=None, roles=[])
    with pytest.raises(HTTPException) as exc:
        get_request_estate_id(req, user)  # type: ignore[arg-type]
    assert exc.value.status_code == 403


def test_excel_save_upload_rejects_oversized_stream() -> None:
    service = TabularImportService()
    original_limit = service.MAX_UPLOAD_BYTES
    service.MAX_UPLOAD_BYTES = 16
    try:
        upload = MagicMock()
        upload.filename = "big.csv"
        upload.file = io.BytesIO(b"a" * 32)
        with pytest.raises(HTTPException) as exc:
            service.save_upload(upload)
        assert exc.value.status_code == 413
    finally:
        service.MAX_UPLOAD_BYTES = original_limit


@pytest.mark.asyncio
async def test_middleware_rejects_oversized_chunked_body_and_sanitizes_request_id() -> None:
    captured_headers: list[tuple[bytes, bytes]] = []

    async def ok_app(scope, receive, send):
        while True:
            msg = await receive()
            if not msg.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.end", "body": b"ok"})

    mw = EstateCoreMiddleware(ok_app)

    # 1. Malicious X-Request-ID (log injection attempt) must be replaced by a UUID
    scope_ok = {
        "type": "http",
        "method": "GET",
        "path": "/health",
        "headers": [(b"x-request-id", b"bad\nid\rinjection")],
    }

    async def empty_receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def capture_send(msg: Message) -> None:
        if msg["type"] == "http.response.start":
            captured_headers.extend(msg.get("headers") or [])

    await mw(scope_ok, empty_receive, capture_send)
    rid = dict(captured_headers).get(b"x-request-id", b"").decode()
    assert "\n" not in rid and "\r" not in rid and len(rid) == 36

    # 2. Chunked POST exceeding MAX_REQUEST_SIZE without Content-Length must get 413
    responses: list[dict] = []
    scope_big = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/auth/login",
        "headers": [],
    }
    sent_chunks = iter(
        [
            {"type": "http.request", "body": b"x" * (MAX_REQUEST_SIZE // 2 + 1), "more_body": True},
            {
                "type": "http.request",
                "body": b"x" * (MAX_REQUEST_SIZE // 2 + 1),
                "more_body": False,
            },
        ]
    )

    async def chunked_receive() -> Message:
        return next(sent_chunks)

    async def record_send(msg: Message) -> None:
        responses.append(msg)

    await mw(scope_big, chunked_receive, record_send)
    assert responses[0]["status"] == 413

    # 3. Cookie-authenticated POST without X-CSRF-Token must get 403
    csrf_responses: list[dict] = []
    scope_csrf = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/payments",
        "headers": [(b"cookie", b"access_token=a.b.c; csrf_token=tok123")],
    }

    async def csrf_send(msg: Message) -> None:
        csrf_responses.append(msg)

    await mw(scope_csrf, empty_receive, csrf_send)
    assert csrf_responses[0]["status"] == 403


def test_jwt_tokens_include_kid_header_and_roundtrip() -> None:
    import jwt

    from app.core.security import _jwt_key_id, create_access_token, decode_token

    token = create_access_token(subject="user-42", mfa_authenticated=True)
    header = jwt.get_unverified_header(token)
    assert header.get("kid") == _jwt_key_id()
    payload = decode_token(token)
    assert payload["sub"] == "user-42"
    assert payload["type"] == "access"
    assert payload["mfa_auth"] is True


def test_fernet_sensitive_value_roundtrip_and_legacy_plaintext() -> None:
    from app.core.security import decrypt_sensitive_value, encrypt_sensitive_value

    raw = "JBSWY3DPEHPK3PXP"
    encrypted = encrypt_sensitive_value(raw)
    assert encrypted is not None and encrypted.startswith("enc:v1:")
    assert raw not in encrypted
    assert decrypt_sensitive_value(encrypted) == raw
    # Legacy unencrypted secret still readable cleanly
    assert decrypt_sensitive_value(raw) == raw


@pytest.mark.asyncio
async def test_token_blacklist_hashes_tokens_before_storage() -> None:
    from app.services.token_blacklist import _FALLBACK_BLACKLIST, TokenBlacklistService

    _FALLBACK_BLACKLIST.clear()
    svc = TokenBlacklistService()
    svc.redis = None
    raw_token = "header.payload.signature-secret"
    digest = svc._token_digest(raw_token)

    await svc.blacklist_token(raw_token, expires_in_seconds=120)
    assert raw_token not in _FALLBACK_BLACKLIST
    assert digest in _FALLBACK_BLACKLIST
    assert await svc.is_blacklisted(raw_token) is True
    assert await svc.is_blacklisted("other.token.value") is False


def test_audit_service_verify_chain_and_pii_redaction() -> None:
    from uuid import uuid4

    from app.services.audit import AuditService, _compute_entry_hash, _redact_payload

    redacted = _redact_payload(
        {
            "email": "user@example.com",
            "password": "secret-password",
            "nested": {"mfa_secret": "ABC", "amount": 500},
        }
    )
    assert redacted["password"] == "[REDACTED]"
    assert redacted["nested"]["mfa_secret"] == "[REDACTED]"
    assert redacted["nested"]["amount"] == 500

    uid = uuid4()
    h1 = _compute_entry_hash(
        previous_hash=AuditService.GENESIS_HASH,
        action="auth.login_failed",
        user_id=uid,
        resource_type="user",
        resource_id=str(uid),
        old_values=None,
        new_values={"attempts": 1},
        ip_address="192.0.2.1",
        request_id="req-1",
    )
    e1 = SimpleNamespace(
        id=1,
        action="auth.login_failed",
        user_id=uid,
        resource_type="user",
        resource_id=str(uid),
        old_values=None,
        new_values={"attempts": 1},
        ip_address="192.0.2.1",
        request_id="req-1",
        previous_hash=AuditService.GENESIS_HASH,
        entry_hash=h1,
    )
    h2 = _compute_entry_hash(
        previous_hash=h1,
        action="auth.account_locked",
        user_id=uid,
        resource_type="user",
        resource_id=str(uid),
        old_values=None,
        new_values={"attempts": 5},
        ip_address="192.0.2.1",
        request_id="req-2",
    )
    e2 = SimpleNamespace(
        id=2,
        action="auth.account_locked",
        user_id=uid,
        resource_type="user",
        resource_id=str(uid),
        old_values=None,
        new_values={"attempts": 5},
        ip_address="192.0.2.1",
        request_id="req-2",
        previous_hash=h1,
        entry_hash=h2,
    )
    assert AuditService.verify_chain([e1, e2]) is True

    # Tampering breaks chain verification
    e1.new_values = {"attempts": 99}
    assert AuditService.verify_chain([e1, e2]) is False


def test_get_client_ip_trusts_only_configured_proxies(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import settings
    from app.core.limiter import get_client_ip

    monkeypatch.setattr(settings, "TRUSTED_PROXY_CIDRS", ["10.0.0.0/8"], raising=False)

    untrusted_req = SimpleNamespace(
        client=SimpleNamespace(host="198.51.100.25"),
        headers={"X-Forwarded-For": "203.0.113.9"},
    )
    assert get_client_ip(untrusted_req) == "198.51.100.25"

    trusted_req = SimpleNamespace(
        client=SimpleNamespace(host="10.2.3.4"),
        headers={"X-Forwarded-For": "203.0.113.9, 10.2.3.4"},
    )
    assert get_client_ip(trusted_req) == "203.0.113.9"


def test_verify_mpesa_callback_origin_enforces_token_and_allowlist(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.v1.endpoints.payments import _verify_mpesa_callback_origin
    from app.core.config import settings

    monkeypatch.setattr(settings, "MPESA_CALLBACK_TOKEN", "mpesa-secret-tok", raising=False)
    monkeypatch.setattr(settings, "MPESA_CALLBACK_ALLOWED_IPS", ["196.201.214.0/24"], raising=False)
    monkeypatch.setattr(settings, "TRUSTED_PROXY_CIDRS", [], raising=False)

    bad_ip_req = SimpleNamespace(
        client=SimpleNamespace(host="198.51.100.1"),
        headers={},
        query_params={"token": "mpesa-secret-tok"},
    )
    with pytest.raises(HTTPException) as exc1:
        _verify_mpesa_callback_origin(bad_ip_req)
    assert exc1.value.status_code == 403

    bad_tok_req = SimpleNamespace(
        client=SimpleNamespace(host="196.201.214.200"),
        headers={},
        query_params={"token": "wrong"},
    )
    with pytest.raises(HTTPException) as exc2:
        _verify_mpesa_callback_origin(bad_tok_req)
    assert exc2.value.status_code == 403

    good_req = SimpleNamespace(
        client=SimpleNamespace(host="196.201.214.200"),
        headers={},
        query_params={"token": "mpesa-secret-tok"},
    )
    _verify_mpesa_callback_origin(good_req)


def test_excel_parser_rejects_bad_magic_zip_bomb_and_neutralizes_csv(tmp_path) -> None:
    import zipfile

    from excel.parser import ExcelParser
    from excel.tabular_reader import sanitize_csv_cell

    parser = ExcelParser()

    fake_xlsx = tmp_path / "fake.xlsx"
    fake_xlsx.write_bytes(b"NOT_A_ZIP_FILE")
    with pytest.raises(ValueError, match="bad file signature"):
        parser.validate_file(str(fake_xlsx))

    xxe_xlsx = tmp_path / "xxe.xlsx"
    with zipfile.ZipFile(xxe_xlsx, "w") as zf:
        zf.writestr("xl/workbook.xml", '<?xml version="1.0"?><!DOCTYPE foo><root/>')
    with pytest.raises(ValueError, match="DOCTYPE or ENTITY"):
        parser.validate_file(str(xxe_xlsx))

    assert sanitize_csv_cell("=CMD|'/C calc'!A0") == "'=CMD|'/C calc'!A0"
    assert sanitize_csv_cell("+1+1") == "'+1+1"
    assert sanitize_csv_cell("@SUM(A1)") == "'@SUM(A1)"
    assert sanitize_csv_cell("Plot 12") == "Plot 12"


def test_rag_scrub_pii_redacts_sensitive_tokens() -> None:
    from app.ai.services.rag_impl import scrub_pii

    fake_api_key = "sk-" + "1234567890abcdef1234"
    sample = (
        "Contact jane.doe@example.com or +254712345678, "
        "National ID: 12345678, token eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiIxIn0.c2ln, "
        f"and key {fake_api_key}."
    )
    cleaned = scrub_pii(sample)
    assert "jane.doe@example.com" not in cleaned
    assert "+254712345678" not in cleaned
    assert "12345678" not in cleaned
    assert "eyJhbGciOiJSUzI1NiJ9" not in cleaned
    assert fake_api_key not in cleaned
    assert "[EMAIL_REDACTED]" in cleaned
    assert "[PHONE_REDACTED]" in cleaned
    assert "[ID_REDACTED]" in cleaned
    assert "[TOKEN_REDACTED]" in cleaned
    assert "[API_KEY_REDACTED]" in cleaned


@pytest.mark.asyncio
async def test_audit_log_safe_swallows_db_failures() -> None:
    from app.services.audit import AuditService

    class BrokenSession:
        def add(self, _obj) -> None:
            raise RuntimeError("mock db offline")

        async def execute(self, _stmt):
            raise RuntimeError("mock db offline")

        async def flush(self) -> None:
            raise RuntimeError("mock db offline")

    await AuditService.log_safe(
        db=BrokenSession(),  # type: ignore[arg-type]
        action="finance.transaction_created",
        resource_type="transaction",
        resource_id="99",
    )


def test_audit_router_mounted_on_api_v1() -> None:
    from app.api.v1.api import api_router
    from app.api.v1.endpoints.audit import router as audit_router

    audit_paths = {getattr(route, "path", None) for route in audit_router.routes}
    assert "/logs" in audit_paths
    assert "/verify-chain" in audit_paths
    included_prefixes = {
        getattr(getattr(route, "include_context", None), "prefix", None)
        or getattr(route, "prefix", None)
        for route in api_router.routes
    }
    assert "/audit" in included_prefixes


def test_rate_limiter_fails_loudly_without_redis_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Staging/production startup fails loudly if Redis rate-limit storage is unreachable."""
    import redis as _redis

    from app.core.config import settings
    from app.core.limiter import _resolve_storage_uri

    class _DownRedis:
        @staticmethod
        def from_url(*_args, **_kwargs):
            raise ConnectionError("redis unreachable")

    monkeypatch.setattr(settings, "ENVIRONMENT", "production", raising=False)
    monkeypatch.setattr(_redis, "Redis", _DownRedis)

    with pytest.raises(RuntimeError, match="Redis is required for rate limiting in production"):
        _resolve_storage_uri()


@pytest.mark.asyncio
async def test_login_rate_limit_enforces_429(
    client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """POST /auth/login enforces @limiter.limit('30/minute') and returns HTTP 429 on excess."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "TRUSTED_PROXY_CIDRS", ["127.0.0.1/32"], raising=False)
    headers = {"X-Forwarded-For": "203.0.113.77"}
    payload = {"email": "ratelimit-probe@example.com", "password": "wrong-password-attempt"}

    statuses: list[int] = []
    for _ in range(32):
        resp = await client.post("/api/v1/auth/login", json=payload, headers=headers)
        statuses.append(resp.status_code)
        if resp.status_code == 429:
            break

    assert 429 in statuses, f"Expected HTTP 429 rate limit response, got {statuses}"
