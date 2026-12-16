"""
F-04 regression test: generic 500 handler must not leak raw exception text.

Injects a route that raises a deliberate unhandled exception and verifies:
- Response body contains a correlation ID (UUID format)
- Response body does NOT contain the raw exception message
- Response status is 500
"""

import re

import pytest
from fastapi import APIRouter
from httpx import AsyncClient

from app.main import app

# Register a test-only route that raises a deliberate unhandled exception.
# We use a unique path to avoid collisions with real routes.
_test_router = APIRouter()

@_test_router.get("/_test/trigger-500")
async def trigger_500():
    raise RuntimeError("SENTINEL_SECRET_INTERNAL_ERROR_DO_NOT_EXPOSE")

app.include_router(_test_router)

UUID_PATTERN = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    re.IGNORECASE,
)


@pytest.mark.asyncio
async def test_500_handler_does_not_leak_exception_text(client: AsyncClient):
    """F-04: Raw exception message must never appear in the response body."""
    response = await client.get("/_test/trigger-500")
    assert response.status_code == 500
    body = response.text
    assert "SENTINEL_SECRET_INTERNAL_ERROR_DO_NOT_EXPOSE" not in body, (
        "FAIL: raw exception text was returned to the client"
    )


@pytest.mark.asyncio
async def test_500_handler_returns_correlation_id(client: AsyncClient):
    """F-04: Response must contain a UUID correlation ID for log tracing."""
    response = await client.get("/_test/trigger-500")
    assert response.status_code == 500
    body = response.text
    assert UUID_PATTERN.search(body), (
        "FAIL: no UUID correlation ID found in 500 response body"
    )


@pytest.mark.asyncio
async def test_500_handler_returns_generic_message(client: AsyncClient):
    """F-04: Response message must be generic, not a Python traceback or class name."""
    response = await client.get("/_test/trigger-500")
    assert response.status_code == 500
    data = response.json()
    assert data["success"] is False
    assert "RuntimeError" not in data.get("message", ""), (
        "FAIL: exception class name leaked into response message"
    )
    assert "Traceback" not in data.get("message", ""), (
        "FAIL: traceback leaked into response message"
    )
