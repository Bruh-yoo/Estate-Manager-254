"""Application middleware configuration."""

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse


def setup_middleware(app):
    """Setup middleware for the application."""
    # Rate limiter
    limiter = Limiter(key_func=get_remote_address)
    app.state.limiter = limiter

    # Rate limit exceeded handler
    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request, exc):
        """Handle rate limit exceeded errors."""
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "success": False,
                "data": None,
                "message": f"Rate limit exceeded: {exc.detail}",
                "errors": [{"code": "RATE_LIMIT_EXCEEDED"}]
            }
        )

    # CORS middleware
    from starlette.middleware.cors import CORSMiddleware
    from app.core.config import settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request logging middleware
    import time
    import structlog

    logger = structlog.get_logger()

    @app.middleware("http")
    async def log_requests(request, call_next):
        """Log all requests."""
        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time

        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(duration * 1000, 2),
        )

        return response