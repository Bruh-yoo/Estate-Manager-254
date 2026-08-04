"""
Estate Manager Backend Application.

This is the main entry point for the Estate Manager FastAPI application.
It initializes all core components:
- Logging system
- FastAPI application
- Security middleware
- Request middleware
- Exception handlers
- API routes

The application follows a modular architecture with:
- Core: Configuration, security, logging, middleware
- DB: Database connection and models
- Models: SQLAlchemy ORM models
- Schemas: Pydantic models for request/response validation
- Services: Business logic layer
- Repositories: Data access layer
- API: Route handlers and endpoints
"""

from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import setup_middleware
from app.core.security import setup_security
from app.core.exceptions import register_exception_handlers
from app.api.v1.api import api_router
from fastapi import FastAPI
import structlog


# =========================================================================
# Application Lifespan
# =========================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    # Startup
    logger = structlog.get_logger()

    # Check critical environment variables
    if not settings.JWT_SECRET_KEY:
        logger.error("startup_error", message="JWT_SECRET_KEY not set")
        raise RuntimeError("JWT_SECRET_KEY environment variable is required")

    if not settings.SECRET_KEY:
        logger.error("startup_error", message="SECRET_KEY not set")
        raise RuntimeError("SECRET_KEY environment variable is required")

    if settings.ENVIRONMENT == "production":
        if settings.DEBUG:
            logger.error("startup_error", message="DEBUG=True in production")
            raise RuntimeError("DEBUG must be False in production")

        if not settings.SENTRY_DSN:
            logger.warning("startup_warning", message="SENTRY_DSN not set in production")

    logger.info("startup_complete", environment=settings.ENVIRONMENT)
    
    yield
    
    # Shutdown
    logger.info("shutdown_complete")


# =========================================================================
# Application Initialization
# =========================================================================

# Setup structured logging first, before any other initialization
# This ensures all components can log properly from the start
setup_logging()

# Create FastAPI application with configuration
# - title: Application name shown in docs
# - description: API description
# - version: API version
# - openapi_url: Path to OpenAPI schema
# - docs_url: Path to Swagger UI
# - redoc_url: Path to ReDoc documentation
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise estate management platform for Kenyan gated communities",
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)


# Setup security middleware (adds security headers to all responses)
setup_security(app)

# Setup request middleware (CORS, rate limiting, logging)
setup_middleware(app)

# Register exception handlers for consistent error responses
register_exception_handlers(app)

# Include API router with versioned prefix
# All routes in api_router will be prefixed with /api/v1
app.include_router(api_router, prefix=settings.API_V1_STR)


# =========================================================================
# Health Check Endpoints
# =========================================================================

@app.get("/")
async def root():
    """
    Root endpoint.

    Returns basic application information.
    This endpoint is not versioned and provides a simple
    entry point for health checks and API discovery.

    Returns:
        dict: Application welcome message and version info
    """
    return {
        "message": "Welcome to Estate Manager API",
        "version": settings.VERSION,
        "docs": f"{settings.API_V1_STR}/docs",
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint.

    Used by load balancers and monitoring systems to verify
    the application is running and responsive.

    Returns:
        dict: Health status and version
    """
    return {"status": "healthy", "version": settings.VERSION}
