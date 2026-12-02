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
from app.core.middleware import EstateCoreMiddleware, MAX_REQUEST_SIZE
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
            {"type": "http.request", "body": b"x" * (MAX_REQUEST_SIZE // 2 + 1), "more_body": False},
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
