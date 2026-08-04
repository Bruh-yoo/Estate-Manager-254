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

from app.core.config import settings

# =========================================================================
# Request Size Limits
# =========================================================================

MAX_REQUEST_SIZE = 10 * 1024 * 1024  # 10MB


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
    # Request Logging Middleware
    # =========================================================================

    # Get structlog logger for structured logging
    logger = structlog.get_logger()

    @app.middleware("http")
    async def add_request_id_header(request, call_next):
        """
        Add request ID for distributed tracing.

        This middleware adds a unique request ID to each request.
        The ID is taken from the X-Request-ID header if present,
        otherwise a new UUID is generated.
        """
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["x-request-id"] = request_id

        return response

    # =========================================================================
    # Request Size Limit Middleware
    # =========================================================================

    @app.middleware("http")
    async def check_request_size(request, call_next):
        """
        Prevent oversized requests (DoS protection).

        Streams the request body and counts actual bytes received,
        which cannot be bypassed by omitting the Content-Length header
        (e.g. chunked transfer encoding attacks).
        """
        if request.method in ["POST", "PUT", "PATCH"]:
            # Fast-path: reject immediately if Content-Length is declared and too large
            content_length = request.headers.get("content-length")
            if content_length and int(content_length) > MAX_REQUEST_SIZE:
                return JSONResponse(
                    status_code=status.HTTP_413_PAYLOAD_TOO_LARGE,
                    content={"success": False, "message": "Request body too large"},
                )

            # Slow-path: stream and count bytes for chunked / no Content-Length requests
            body_size = 0
            async for chunk in request.stream():
                body_size += len(chunk)
                if body_size > MAX_REQUEST_SIZE:
                    return JSONResponse(
                        status_code=status.HTTP_413_PAYLOAD_TOO_LARGE,
                        content={"success": False, "message": "Request body too large"},
                    )

        return await call_next(request)

    @app.middleware("http")
    async def log_requests(request, call_next):
        """
        Log all HTTP requests.

        This middleware logs request information after the response is generated,
        including:
        - HTTP method (GET, POST, etc.)
        - Request path
        - Response status code
        - Request duration in milliseconds

        The log entry is structured for easy parsing and analysis.

        Args:
            request: The incoming HTTP request
            call_next: Function to call the next middleware/handler

        Returns:
            The HTTP response
        """
        # Record start time for duration calculation
        start_time = time.time()

        # Process the request through the application
        response = await call_next(request)

        # Calculate request duration
        duration = time.time() - start_time

        # Log the request with structured data
        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(duration * 1000, 2),
        )

        return response
