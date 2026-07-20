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

from sqlalchemy import MetaData, event
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import Pool

from app.core.config import settings
import structlog

logger = structlog.get_logger()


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

# Create async SQLAlchemy engine
# Uses asyncpg driver for async PostgreSQL connections
# Connection pool settings:
# - pool_pre_ping: Verify connections are alive before use
# - pool_size: Number of connections to keep open (20)
# - max_overflow: Additional connections allowed under load (30)
engine = create_async_engine(
    str(settings.DATABASE_URL),
    echo=settings.DEBUG,  # Log SQL queries in debug mode
    pool_pre_ping=True,   # Verify connections before use
    pool_size=20,         # Base connection pool size
    max_overflow=30,      # Additional connections under load
)


# =========================================================================
# Session Factory
# =========================================================================

# Create async session factory
# - expire_on_commit=False: Objects remain usable after commit
# - autocommit=False: Explicit transaction control
# - autoflush=False: Manual flush control
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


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
    async with AsyncSessionLocal() as session:
        yield session