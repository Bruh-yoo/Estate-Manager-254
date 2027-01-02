"""
Database session and base models.

This module provides:
- Async SQLAlchemy engine with connection pooling
- Async session factory for database operations
- Base model class with naming conventions

The async engine is configured with:
- Connection pooling for performance
- Pre-ping to verify connections are alive
- Automatic connection management
- Connection pool monitoring for leak detection
"""

from contextvars import ContextVar
from typing import Any

import structlog
from sqlalchemy import MetaData, event, text
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.pool import NullPool, Pool

from app.core.config import settings
from app.db.url import (
    is_supabase_url,
    is_transaction_pooler_url,
    normalize_async_database_url,
)

logger = structlog.get_logger()

# Per-request PostgreSQL RLS tenant context (reset when get_db exits)
_rls_estate_id: ContextVar[int | None] = ContextVar("rls_estate_id", default=None)
_rls_bypass: ContextVar[bool] = ContextVar("rls_bypass", default=False)


def get_rls_estate_id() -> int | None:
    """Return the active request's RLS estate_id, if bound."""
    return _rls_estate_id.get()


def set_rls_estate_id(estate_id: int | None) -> None:
    """Bind or clear the ContextVar holding the active tenant estate_id."""
    _rls_estate_id.set(estate_id)


def get_rls_bypass() -> bool:
    """Return whether explicit superadmin RLS bypass is active."""
    return _rls_bypass.get()


def set_rls_bypass(enabled: bool) -> None:
    """Enable or disable explicit RLS bypass in ContextVar (for superadmin only)."""
    _rls_bypass.set(bool(enabled))


async def apply_rls_estate_context(db, estate_id: int | None) -> None:
    """Propagate app.current_estate_id to the current PostgreSQL transaction.

    On SQLite (unit tests), only updates the ContextVar. On PostgreSQL, sets
    ``app.current_estate_id`` transaction-locally so fail-closed RLS policies
    enforce database-level tenant isolation for the remainder of the transaction
    (and subsequent transactions via the ``after_begin`` session hook).
    """
    _rls_estate_id.set(estate_id)
    _rls_bypass.set(False)
    try:
        bind = db.get_bind()
        dialect_name = bind.dialect.name if bind is not None else ""
    except Exception:
        dialect_name = ""
    if dialect_name == "postgresql":
        await db.execute(
            text("SELECT set_config('app.current_estate_id', :eid, true)"),
            {"eid": "" if estate_id is None else str(estate_id)},
        )
        await db.execute(
            text("SELECT set_config('app.rls_bypass', 'off', true)"),
        )


async def apply_rls_bypass(db, enabled: bool) -> None:
    """Explicitly enable/disable PostgreSQL RLS bypass for platform superadmin."""
    _rls_bypass.set(bool(enabled))
    if enabled:
        _rls_estate_id.set(None)
    else:
        _rls_estate_id.set(None)
    try:
        bind = db.get_bind()
        dialect_name = bind.dialect.name if bind is not None else ""
    except Exception:
        dialect_name = ""
    if dialect_name == "postgresql":
        await db.execute(
            text("SELECT set_config('app.rls_bypass', :val, true)"),
            {"val": "on" if enabled else "off"},
        )
        if enabled:
            await db.execute(text("SELECT set_config('app.current_estate_id', '', true)"))


@event.listens_for(Session, "after_begin")
def _apply_rls_on_begin(session, transaction, connection):
    """Automatically bind RLS GUCs whenever a Postgres tx begins."""
    if connection.dialect.name != "postgresql":
        return
    if _rls_bypass.get():
        connection.execute(text("SELECT set_config('app.rls_bypass', 'on', true)"))
        connection.execute(text("SELECT set_config('app.current_estate_id', '', true)"))
        return
    connection.execute(text("SELECT set_config('app.rls_bypass', 'off', true)"))
    eid = _rls_estate_id.get()
    if eid is not None:
        connection.execute(
            text("SELECT set_config('app.current_estate_id', :eid, true)"),
            {"eid": str(eid)},
        )


# =========================================================================
# Connection Pool Monitoring
# =========================================================================


@event.listens_for(Pool, "connect")
def receive_connect(dbapi_conn, connection_record):
    """Log when a new connection is established."""
    logger.info("db_connection_opened")


@event.listens_for(Pool, "checkin")
def receive_checkin(dbapi_conn, connection_record):
    """Log when a connection is returned to the pool."""
    logger.debug("db_connection_returned")


@event.listens_for(Pool, "checkout")
def receive_checkout(dbapi_conn, connection_record, connection_proxy):
    """Log when a connection is taken from the pool."""
    logger.debug("db_connection_acquired")


@event.listens_for(Pool, "detach")
def receive_detach(dbapi_conn, connection_record):
    """Log when a connection is detached (closed)."""
    logger.warning("db_connection_detached")


# =========================================================================
# Database Engine
# =========================================================================

# Create async SQLAlchemy engine lazily.
# The engine must be created in the active event loop context rather than
# at module import time, otherwise asyncpg can attach the connection pool
# to the wrong loop and raise loop-affinity errors in pytest.
engine = None
AsyncSessionLocal = None
_session_factory = None


def _build_engine():
    """Build the async SQLAlchemy engine once per process."""
    global engine

    if engine is None:
        raw_db_url = str(settings.DATABASE_URL)
        _db_url, connect_args = normalize_async_database_url(
            raw_db_url,
            environment=settings.ENVIRONMENT,
            disable_prepared_statements=settings.DB_DISABLE_PREPARED_STATEMENTS,
        )
        _engine_kwargs: dict[str, Any] = {
            "echo": settings.DEBUG,
            "pool_pre_ping": True,
        }
        if connect_args:
            _engine_kwargs["connect_args"] = connect_args

        if not _db_url.startswith("sqlite"):
            _engine_kwargs["pool_recycle"] = settings.DB_POOL_RECYCLE
            if settings.DB_USE_NULL_POOL:
                _engine_kwargs["poolclass"] = NullPool
            else:
                managed_pool = is_supabase_url(raw_db_url) or is_transaction_pooler_url(raw_db_url)
                default_size = 5 if managed_pool else 20
                default_overflow = 10 if managed_pool else 30
                _engine_kwargs["pool_size"] = (
                    settings.DB_POOL_SIZE if settings.DB_POOL_SIZE is not None else default_size
                )
                _engine_kwargs["max_overflow"] = (
                    settings.DB_MAX_OVERFLOW
                    if settings.DB_MAX_OVERFLOW is not None
                    else default_overflow
                )

        engine = create_async_engine(_db_url, **_engine_kwargs)

    return engine


# =========================================================================
# Session Factory
# =========================================================================

# Create async session factory lazily so it can be bound in the correct
# running event loop context for async tests and real runtime requests.
# - expire_on_commit=False: Objects remain usable after commit
# - autocommit=False: Explicit transaction control
# - autoflush=False: Manual flush control


def _get_session_factory():
    """Return a sessionmaker bound to the lazily-created engine."""
    global AsyncSessionLocal, _session_factory

    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=_build_engine(),
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
        AsyncSessionLocal = _session_factory

    return _session_factory


# =========================================================================
# Base Model Class
# =========================================================================


class Base(AsyncAttrs, DeclarativeBase):
    """
    Base class for all SQLAlchemy models.

    Combines:
    - AsyncAttrs: Provides async support for model operations
    - DeclarativeBase: SQLAlchemy's declarative base for ORM

    Includes naming conventions for database constraints:
    - ix: Index names
    - uq: Unique constraint names
    - ck: Check constraint names
    - fk: Foreign key constraint names
    - pk: Primary key constraint names

    These conventions ensure consistent naming in the database
    and make it easier to identify constraints in error messages.
    """

    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


# =========================================================================
# Database Dependency
# =========================================================================


async def get_db():
    """
    Get database session for dependency injection.

    This is a FastAPI dependency that provides a database session
    to route handlers. The session is automatically closed after
    the request is processed.

    Usage in route handlers:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(User))
            return result.scalars().all()

    Yields:
        AsyncSession: SQLAlchemy async session
    """
    session_factory = _get_session_factory()
    token = _rls_estate_id.set(None)
    bypass_token = _rls_bypass.set(False)
    try:
        async with session_factory() as session:
            yield session
    finally:
        _rls_bypass.reset(bypass_token)
        _rls_estate_id.reset(token)
