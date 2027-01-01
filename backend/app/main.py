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
from pathlib import Path

import redis.asyncio as aioredis
import structlog
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.api import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import setup_middleware
from app.core.security import setup_security
from app.db.session import _get_session_factory, get_db

_BACKEND_DIR = Path(__file__).resolve().parents[1]


def _alembic_heads() -> set[str]:
    """Return expected Alembic head revision IDs from alembic.ini."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    cfg = Config(str(_BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(_BACKEND_DIR / "alembic"))
    return set(ScriptDirectory.from_config(cfg).get_heads())


async def _check_alembic_schema(db: AsyncSession) -> tuple[str, str]:
    """Verify PostgreSQL alembic_version matches head when Alembic manages the schema."""
    try:
        bind = db.get_bind()
        if bind is None or bind.dialect.name != "postgresql":
            return "ok", "non_postgresql"
        has_version_tbl = (
            await db.execute(text("SELECT to_regclass('public.alembic_version')"))
        ).scalar_one_or_none()
        if not has_version_tbl:
            if settings.ENVIRONMENT in ("staging", "production"):
                return "uninitialized", "missing_alembic_version"
            return "ok", "unmanaged_dev"
        heads = _alembic_heads()
        rows = (await db.execute(text("SELECT version_num FROM alembic_version"))).scalars().all()
        current = set(rows)
        if not current:
            return "uninitialized", "empty_alembic_version"
        if current != heads:
            return "behind_head", f"current={sorted(current)} expected={sorted(heads)}"
        return "ok", next(iter(current))
    except Exception as exc:
        return "error", type(exc).__name__


# =========================================================================
# Application Lifespan
# =========================================================================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    # Startup
    logger = structlog.get_logger()

    # Check critical environment variables
    if not settings.JWT_PRIVATE_KEY and not settings.JWT_SECRET_KEY:
        logger.error("startup_error", message="JWT_PRIVATE_KEY not set")
        raise RuntimeError("JWT_PRIVATE_KEY environment variable is required")

    if not settings.SECRET_KEY:
        logger.error("startup_error", message="SECRET_KEY not set")
        raise RuntimeError("SECRET_KEY environment variable is required")

    if settings.ENVIRONMENT in ("staging", "production"):
        if settings.DEBUG:
            logger.error("startup_error", message="DEBUG=True in staging/production")
            raise RuntimeError("DEBUG must be False in staging/production")

        if not settings.SENTRY_DSN:
            logger.warning("startup_warning", message="SENTRY_DSN not set in staging/production")

        # Refuse to start in staging/production if database migrations are behind head
        session_factory = _get_session_factory()
        async with session_factory() as db:
            schema_status, schema_detail = await _check_alembic_schema(db)
        if schema_status != "ok":
            logger.error(
                "startup_schema_drift",
                status=schema_status,
                detail=schema_detail,
            )
            raise RuntimeError(
                f"Database schema check failed ({schema_status}: {schema_detail}); "
                "run 'alembic upgrade head' before starting backend"
            )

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
_expose_docs = settings.ENVIRONMENT not in ("production", "staging") or settings.DEBUG

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise estate management platform for Kenyan gated communities",
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json" if _expose_docs else None,
    docs_url=f"{settings.API_V1_STR}/docs" if _expose_docs else None,
    redoc_url=f"{settings.API_V1_STR}/redoc" if _expose_docs else None,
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
    payload = {
        "message": "Welcome to Estate Manager API",
        "version": settings.VERSION,
    }
    if _expose_docs:
        payload["docs"] = f"{settings.API_V1_STR}/docs"
    return payload


@app.get("/health")
async def health():
    """
    Liveness probe.
    Returns 200 as long as the application process is running.
    """
    return {"status": "healthy"}


@app.get("/ready")
async def ready(db: AsyncSession = Depends(get_db)):
    """
    Readiness probe.
    Checks connections to critical dependencies (Postgres, Redis).
    """
    ready_logger = structlog.get_logger()
    checks = {}

    # Check Postgres and Alembic migration status
    try:
        await db.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
        schema_status, schema_detail = await _check_alembic_schema(db)
        if schema_status != "ok":
            ready_logger.warning(
                "readiness_schema_drift", status=schema_status, detail=schema_detail
            )
            checks["schema"] = schema_status
    except Exception as e:
        ready_logger.warning("readiness_postgres_failed", error=type(e).__name__)
        checks["postgres"] = "unavailable"

    # Check Redis
    r = None
    try:
        r = aioredis.from_url(str(settings.REDIS_URL))
        await r.ping()
        checks["redis"] = "ok"
    except Exception as e:
        ready_logger.warning("readiness_redis_failed", error=type(e).__name__)
        checks["redis"] = "unavailable"
    finally:
        if r is not None:
            try:
                await r.close()
            except Exception:
                pass

    healthy = all(v == "ok" for v in checks.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "ready" if healthy else "not_ready",
            "checks": checks,
            "version": settings.VERSION,
        },
    )
