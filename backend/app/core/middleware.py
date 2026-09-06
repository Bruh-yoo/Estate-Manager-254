"""
Application middleware configuration.

This module provides middleware components for the Estate Manager application:
- Rate limiting to prevent abuse and DoS attacks
- CORS handling for cross-origin requests
- Request logging for audit and debugging

Middleware runs on every request and can modify requests/responses
or perform actions before/after request handling.
"""

import time
import uuid

import structlog
from fastapi import status
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings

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

        request_id = headers.get("x-request-id", str(uuid.uuid4()))
        scope.setdefault("state", {})["request_id"] = request_id

        method = scope.get("method", "")

        # Reject oversized requests via Content-Length (primary DoS protection).
        if method in ("POST", "PUT", "PATCH"):
            content_length = headers.get("content-length")
            if content_length and content_length.isdigit() and int(content_length) > MAX_REQUEST_SIZE:
                response = JSONResponse(
                    status_code=status.HTTP_413_PAYLOAD_TOO_LARGE,
                    content={"success": False, "message": "Request body too large"},
                )
                await response(scope, receive, send)
                return

        start_time = time.time()
        status_holder = {"code": None}

        async def send_with_meta(message: Message) -> None:
            if message["type"] == "http.response.start":
                status_holder["code"] = message.get("status", 200)
                mheaders = list(message.get("headers") or [])
                mheaders.append((b"x-request-id", request_id.encode("latin-1")))
                message = dict(message, headers=mheaders)
            await send(message)

        try:
            await self.app(scope, receive, send_with_meta)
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

    # Create rate limiter instance
    # Uses client IP address as the key for rate limiting
    limiter = Limiter(key_func=get_remote_address)

    # Store limiter in app state for use in route decorators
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
    # This allows the frontend to make requests to the API
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],  # Allow all HTTP methods
        allow_headers=["*"],  # Allow all headers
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
