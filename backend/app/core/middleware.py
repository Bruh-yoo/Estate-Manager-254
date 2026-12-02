"""
Application middleware configuration.

This module provides middleware components for the Estate Manager application:
- Rate limiting to prevent abuse and DoS attacks
- CORS handling for cross-origin requests
- Request logging for audit and debugging

Middleware runs on every request and can modify requests/responses
or perform actions before/after request handling.
"""

import re
import time
import uuid

import structlog
from fastapi import status
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings
from app.core.security import is_csrf_valid, parse_cookie_header

_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


class _PayloadTooLargeError(Exception):
    """Internal signal raised when a streamed request body exceeds MAX_REQUEST_SIZE."""

# =========================================================================
# Request Size Limits
# =========================================================================

MAX_REQUEST_SIZE = 10 * 1024 * 1024  # 10MB


class EstateCoreMiddleware:
    """Pure-ASGI core middleware for request IDs, size limits, and logging.

    Implemented as a pure-ASGI middleware (rather than ``@app.middleware`` /
    ``BaseHTTPMiddleware``) so that unhandled exceptions propagate cleanly up to
    FastAPI/Starlette's ``ServerErrorMiddleware``. The generic 500 handler can
    then return its response without the ``BaseHTTPMiddleware`` "re-raise after
    response sent" task-group conflict that would otherwise surface as an
    ``ExceptionGroup`` when the app is driven in-process (e.g. httpx
    ASGITransport).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {}
        for key, value in scope.get("headers", []):
            headers[key.decode("latin-1").lower()] = value.decode("latin-1")

        raw_request_id = headers.get("x-request-id", "")
        request_id = raw_request_id if _REQUEST_ID_RE.match(raw_request_id) else str(uuid.uuid4())
        scope.setdefault("state", {})["request_id"] = request_id

        method = scope.get("method", "")
        path = scope.get("path", "")

        # Enforce double-submit CSRF protection for cookie-authenticated mutations.
        cookies = parse_cookie_header(headers.get("cookie"))
        if not is_csrf_valid(
            method=method,
            path=path,
            authorization_header=headers.get("authorization"),
            cookies=cookies,
            csrf_header=headers.get("x-csrf-token"),
        ):
            response = JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"success": False, "message": "CSRF token missing or invalid"},
            )
            await response(scope, receive, send)
            return

        # Reject oversized requests via Content-Length and streamed byte counting.
        if method in ("POST", "PUT", "PATCH"):
            content_length = headers.get("content-length")
            if content_length and content_length.isdigit() and int(content_length) > MAX_REQUEST_SIZE:
                response = JSONResponse(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    content={"success": False, "message": "Request body too large"},
                )
                await response(scope, receive, send)
                return

        bytes_received = 0

        async def bounded_receive() -> Message:
            nonlocal bytes_received
            message = await receive()
            if message["type"] == "http.request":
                bytes_received += len(message.get("body", b""))
                if bytes_received > MAX_REQUEST_SIZE:
                    raise _PayloadTooLargeError()
            return message

        start_time = time.time()
        status_holder = {"code": None}
        response_started = False

        async def send_with_meta(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                status_holder["code"] = message.get("status", 200)
                mheaders = list(message.get("headers") or [])
                mheaders.append((b"x-request-id", request_id.encode("latin-1")))
                message = dict(message, headers=mheaders)
            await send(message)

        try:
            await self.app(scope, bounded_receive, send_with_meta)
        except _PayloadTooLargeError:
            if not response_started:
                response = JSONResponse(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    content={"success": False, "message": "Request body too large"},
                )
                await response(scope, receive, send)
            return
        except Exception as exc:
            logger.error(
                "request_failed",
                method=method,
                path=scope.get("path", ""),
                request_id=request_id,
                error=str(exc),
            )
            raise

        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.info(
            "request_completed",
            method=method,
            path=scope.get("path", ""),
            status_code=status_holder["code"],
            duration_ms=duration_ms,
            request_id=request_id,
        )


logger = structlog.get_logger()


def setup_middleware(app):
    """
    Setup middleware for the application.

    This function configures and adds all middleware to the FastAPI app:
    1. Rate limiter - protects against abuse
    2. CORS - handles cross-origin requests
    3. Request logging - logs all requests for audit

    The order of middleware matters:
    - Rate limiter is added first to catch abuse early
    - CORS is added to handle preflight requests
    - Request logging is added last to log all requests

    Args:
        app: FastAPI application instance to add middleware to
    """

    # =========================================================================
    # Rate Limiting Configuration
    # =========================================================================

    # Single shared limiter instance for the whole application (Redis-backed
    # when reachable). Endpoint decorators import the same object from
    # app.core.limiter, so counters are consistent across the app.
    from app.core.limiter import limiter

    # Register with the app so slowapi can resolve limits per-request.
    # slowapi.Limiter.init_app was removed in some installed versions, so
    # guard with hasattr to avoid AttributeError on startup.
    if hasattr(limiter, "init_app"):
        try:
            limiter.init_app(app)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("rate_limiter_init_failed", error=str(exc))
    else:
        logger.warning(
            "rate_limiter_init_app_missing",
            message="slowapi.Limiter.init_app not available in installed version; rate limiting via decorators may be limited",
        )

    app.state.limiter = limiter

    # =========================================================================
    # Rate Limit Exceeded Handler
    # =========================================================================

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request, exc):
        """
        Handle rate limit exceeded errors.

        Returns a standardized error response when a client exceeds
        the rate limit. The response follows the application's
        error envelope format.

        Args:
            request: The incoming HTTP request
            exc: The RateLimitExceeded exception

        Returns:
            JSONResponse with 429 status code
        """
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "success": False,
                "data": None,
                "message": f"Rate limit exceeded: {exc.detail}",
                "errors": [{"code": "RATE_LIMIT_EXCEEDED"}]
            }
        )

    # =========================================================================
    # CORS Middleware
    # =========================================================================

    # Add CORS middleware to handle cross-origin requests
    # Restricted to trusted origins with explicit methods and headers.
    # Credentials (cookies) are enabled, so wildcard origins are forbidden.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Request-ID"],
    )

    # =========================================================================
    # Core Request Middleware (request ID, size limit, request logging)
    # =========================================================================

    # Pure-ASGI core middleware. Using a pure-ASGI middleware (instead of
    # @app.middleware / BaseHTTPMiddleware) ensures unhandled exceptions
    # propagate cleanly to ServerErrorMiddleware so the generic 500 handler
    # can return a response without the BaseHTTPMiddleware task-group
    # re-raise conflict.
    app.add_middleware(EstateCoreMiddleware)
