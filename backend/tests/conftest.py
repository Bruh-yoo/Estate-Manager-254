"""
Test configuration and fixtures.

This module provides pytest fixtures for testing the Estate Manager application:
- Database setup and teardown (REQUIRES Postgres test DB in CI)
- Test client for API testing
- Test user and token fixtures

Fixtures are used to provide test dependencies to test functions.
The async fixtures are configured for pytest-asyncio.

DATABASE_URL is REQUIRED for tests - it must point to a Postgres test database.
In CI, a Postgres service container is provided.
Locally, either set DATABASE_URL or use PYTEST_ALLOW_SQLITE=1 for quick iteration (not recommended).
"""

import asyncio
import os
from typing import AsyncGenerator
from urllib.parse import urlparse, urlunparse

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.core.config import settings
from app.db.session import Base, get_db
from app.main import app

if os.getenv("PYTEST_ALLOW_SQLITE", "").lower() == "1":
    settings.DATABASE_URL = "sqlite+aiosqlite:///:memory:"


# =========================================================================
# Test Database Configuration
# =========================================================================

# Create test database engine
# REQUIRES: Explicit DATABASE_URL pointing to a test Postgres instance
# IN CI: Postgres service container provides postgresql+asyncpg://test_user:test_password@localhost:5432/test_estate_db
# LOCALLY: Set DATABASE_URL to a test Postgres DB, or use PYTEST_ALLOW_SQLITE=1 for quick local iteration
#
# This ensures tests use actual Postgres (matching production DB) not in-memory SQLite
# which can mask Postgres-specific issues like transaction handling.

_test_url = str(settings.DATABASE_URL) if settings.DATABASE_URL else ""
allow_sqlite = os.getenv("PYTEST_ALLOW_SQLITE", "").lower() == "1"

if not _test_url and not allow_sqlite:
    raise ValueError(
        "DATABASE_URL environment variable is required for tests. "
        "Set it to your test Postgres database, or set PYTEST_ALLOW_SQLITE=1 "
        "to allow in-memory SQLite for quick local iteration (NOT RECOMMENDED for CI)."
    )

if _test_url and "postgresql" in _test_url:
    parsed = urlparse(_test_url)
    db_name = parsed.path.lstrip("/")
    if db_name == "estate_db":
        parsed = parsed._replace(path="/test_estate_db")
    elif db_name == "test_estate_db":
        parsed = parsed._replace(path="/test_estate_db")
    _test_url = urlunparse(parsed)
    test_url = _test_url
elif _test_url:
    test_url = _test_url
else:
    # Fallback to in-memory SQLite only if explicitly allowed
    test_url = "sqlite+aiosqlite:///:memory:"

engine_args = {"echo": True}
if "sqlite" in test_url:
    engine_args["poolclass"] = StaticPool
    engine_args["connect_args"] = {"check_same_thread": False}

test_engine = create_async_engine(
    test_url,
    **engine_args
)

# Create async session for testing
# - expire_on_commit=False: Objects remain usable after commit
# - autocommit=False: Explicit transaction control
# - autoflush=False: Manual flush control
AsyncSessionTest = async_sessionmaker(
    bind=test_engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# =========================================================================
# Database Override
# =========================================================================

# Override the get_db dependency to use the test database
# This ensures tests use the test database instead of the real one
async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Override get_db for testing.

    Provides a test database session to all route handlers.
    The session is automatically closed after the request.
    """
    async with AsyncSessionTest() as session:
        yield session


# Apply the override to the FastAPI app
app.dependency_overrides[get_db] = override_get_db


# =========================================================================
# Event Loop Fixture
# =========================================================================

@pytest.fixture(scope="session")
def event_loop():
    """
    Create event loop for async tests.

    This fixture provides the event loop for all async test functions.
    It's created once per test session and closed at the end.
    """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# =========================================================================
# Database Setup/Teardown
# =========================================================================

@pytest.fixture(autouse=True)
async def setup_database():
    """
    Create test database tables.

    This fixture:
    1. Creates all tables before tests run
    2. Drops all tables after tests complete

    The autouse=True means it's automatically applied to all tests.
    Uses the Postgres test database configured via DATABASE_URL in CI.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# =========================================================================
# Database Session Fixture
# =========================================================================

@pytest.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    """
    Create database session for tests.

    Provides a fresh database session for each test.
    The session is automatically closed after the test.

    Yields:
        AsyncSession: SQLAlchemy async session
    """
    async with AsyncSessionTest() as session:
        yield session


# =========================================================================
# Test Client Fixture
# =========================================================================

@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """
    Create test client.

    Provides an HTTPX async client for testing API endpoints.
    The client is configured with the FastAPI app.

    Yields:
        AsyncClient: HTTPX async client
    """
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


# =========================================================================
# Test User Fixture
# =========================================================================

@pytest.fixture
async def test_user(db: AsyncSession) -> dict:
    """
    Create test user.

    Creates a test user in the database for use in tests.
    The user is created with a known password for testing.

    Args:
        db: Database session

    Returns:
        dict with user id and email
    """
    from app.models.user import User
    from app.core.security import get_password_hash
    import uuid

    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    user = User(
        email=email,
        password_hash=get_password_hash("Testpassword123"),
        first_name="Test",
        last_name="User",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {"id": user.id, "email": user.email}


# =========================================================================
# Test Token Fixtures
# =========================================================================

@pytest.fixture
async def test_token(test_user: dict) -> str:
    """
    Create test token.

    Creates a JWT access token for the test user.
    The token has no permissions for testing unauthorized access.

    Args:
        test_user: Test user fixture

    Returns:
        str: JWT access token
    """
    from app.core.security import create_access_token

    return create_access_token(subject=str(test_user["id"]))


@pytest.fixture
async def test_token_with_permissions(test_user: dict) -> str:
    """
    Create test token with permissions.

    Creates a JWT access token for the test user with
    a set of permissions for testing authorized access.

    Args:
        test_user: Test user fixture

    Returns:
        str: JWT access token with permissions
    """
    from app.core.security import create_access_token

    return create_access_token(
        subject=str(test_user["id"]),
    permissions=["members:read", "members:write", "properties:read",
                     "contributions:read", "payments:read"],
    )


# ============================================================================
# Auth Headers Fixture
# ============================================================================

@pytest.fixture
async def auth_headers(test_token: str) -> dict:
    """
    Create authorization headers for tests.

    Provides a dict with the Authorization header for use in test requests.

    Args:
        test_token: Test token fixture

    Returns:
        dict: Authorization headers
    """
    return {"Authorization": f"Bearer {test_token}"}
