"""
Test configuration and fixtures.

This module provides pytest fixtures for testing the Estate Manager application:
- Database setup and teardown (REQUIRES Postgres test DB in CI)
- Test client for API testing
- Test user and token fixtures

CRITICAL: Tests must ALWAYS use PostgreSQL in CI environments.
SQLite fallback is intentionally disabled in CI to prevent silent test failures.
"""

import asyncio
import os
from typing import AsyncGenerator
from urllib.parse import urlparse, urlunparse

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.core.config import settings
from app.db.session import Base, get_db
from app.main import app

# Test password loaded from environment — matches TEST_USER_PASSWORD in test_auth.py
TEST_USER_PASSWORD = os.getenv("TEST_USER_PASSWORD", "testpassword123")

# Detect CI environments
IS_CI_ENVIRONMENT = bool(os.getenv("CI") or os.getenv("GITHUB_ACTIONS") or os.getenv("GITLAB_CI"))

# Check for dangerous SQLite fallback attempt in CI
if IS_CI_ENVIRONMENT and os.getenv("PYTEST_ALLOW_SQLITE", "").lower() == "1":
    raise RuntimeError(
        "[FATAL] PYTEST_ALLOW_SQLITE=1 is NOT ALLOWED in CI environments.\n"
        "Reason: SQLite behavior differs from PostgreSQL (async, transactions, isolation).\n"
        "This would cause tests to pass in CI but fail in production.\n"
        "Fix: Ensure CI workflow sets DATABASE_URL to point to a real Postgres instance.\n"
        "See: .github/workflows/ci.yml (backend-test service must have postgres service)"
    )

# For local development ONLY, allow explicit SQLite opt-in
if os.getenv("PYTEST_ALLOW_SQLITE", "").lower() == "1" and not IS_CI_ENVIRONMENT:
    settings.DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# =========================================================================
# Test Database Configuration
# =========================================================================

_test_url = str(settings.DATABASE_URL) if settings.DATABASE_URL else ""
allow_sqlite_local = os.getenv("PYTEST_ALLOW_SQLITE", "").lower() == "1"

if not _test_url:
    if IS_CI_ENVIRONMENT:
        # In CI, this is a fatal error
        raise ValueError(
            "[FATAL] DATABASE_URL environment variable is not set.\n"
            "In CI, DATABASE_URL MUST be provided by the workflow configuration.\n"
            "See .github/workflows/ci.yml for required Postgres service setup.\n"
            "SQLite fallback is explicitly disabled in CI."
        )
    elif not allow_sqlite_local:
        # In local dev, offer clear guidance
        raise ValueError(
            "DATABASE_URL environment variable is required.\n"
            "Options:\n"
            "  1. Set DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/test_db\n"
            "  2. Run: docker-compose up postgres-test\n"
            "     Then: export DATABASE_URL='postgresql+asyncpg://test_user:test_password@localhost:5433/test_estate_db'\n"
            "  3. For quick local iteration ONLY (not recommended): export PYTEST_ALLOW_SQLITE=1"
        )

if _test_url:
    if _test_url.startswith("sqlite"):
        # SQLite URLs (e.g sqlite+aiosqlite:///:memory:) are fragile
        # when passed through urlparse/urlunparse - preserve as-is.
        test_url = _test_url
    else:
        parsed = urlparse(_test_url)
        db_name = parsed.path.lstrip("/")
        if db_name == "estate_db":
            parsed = parsed._replace(path="/test_estate_db")
        elif db_name == "test_estate_db":
            parsed = parsed._replace(path="/test_estate_db")
        test_url = urlunparse(parsed)
else:
    # Fallback to in-memory SQLite only if explicitly allowed AND not in CI
    test_url = "sqlite+aiosqlite:///:memory:"

# Engine and sessionmaker are initialized in setup_database fixture to ensure
# they are created in the correct event loop.
test_engine = None
AsyncSessionTest = None


# =========================================================================
# Database Override
# =========================================================================

# Override the get_db dependency to use the test database.
# The session factory is provided by the active per-test setup fixture so that
# the asyncpg pool stays attached to the loop that created the request.
async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Override get_db for testing.

    Provides a test database session to all route handlers.
    The session is automatically closed after the request.
    """
    global AsyncSessionTest

    if AsyncSessionTest is None:
        # Fallback if fixture hasn't run (unlikely in normal test flow)
        engine = create_async_engine(test_url, echo=True)
        AsyncSessionTest = async_sessionmaker(
            bind=engine,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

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

@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_database():
    """
    Create test database tables.

    This fixture runs per test so the async engine is created and disposed
    in the same event loop context as the test coroutine and its HTTP request
    chain. That avoids the asyncpg loop-affinity error seen in the Postgres
    auth suite.

    This fixture:
    1. Creates all tables before tests run
    2. Drops all tables after tests complete
    """
    global test_engine, AsyncSessionTest

    engine_args = {"echo": True}
    if "sqlite" in test_url:
        engine_args["poolclass"] = StaticPool
        engine_args["connect_args"] = {"check_same_thread": False}

    test_engine = create_async_engine(
        test_url,
        **engine_args
    )
    AsyncSessionTest = async_sessionmaker(
        bind=test_engine,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    app.dependency_overrides[get_db] = override_get_db

    yield AsyncSessionTest

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


# =========================================================================
# Database Session Fixture
# =========================================================================

@pytest_asyncio.fixture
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

@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """
    Create test client.

    Provides an HTTPX async client for testing API endpoints.
    The client is configured with the FastAPI app.

    Yields:
        AsyncClient: HTTPX async client
    """
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as c:
        yield c


# =========================================================================
# Test User Fixture
# =========================================================================

@pytest_asyncio.fixture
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
        password_hash=get_password_hash(TEST_USER_PASSWORD),
        first_name="Test",
        last_name="User",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {"id": user.id, "email": user.email}


# =========================================================================
# Token Fixtures
# =========================================================================

@pytest_asyncio.fixture
async def test_token(test_user: dict) -> str:
    """
    Create test JWT token.

    Creates an access token for the test user.
    Token is valid for testing authenticated endpoints.

    Args:
        test_user: Test user fixture

    Returns:
        str: JWT access token
    """
    from app.core.security import create_access_token
    from datetime import timedelta

    token = create_access_token(
        subject=str(test_user["id"]),
        expires_delta=timedelta(hours=1),
        permissions=["read", "write"],
        roles=["user"],
    )
    return token


@pytest_asyncio.fixture
async def admin_token(test_user: dict, db: AsyncSession) -> str:
    """
    Create admin JWT token.

    Creates an access token for the test user with admin role.

    Args:
        test_user: Test user fixture
        db: Database session

    Returns:
        str: JWT access token with admin role
    """
    from app.core.security import create_access_token
    from datetime import timedelta

    token = create_access_token(
        subject=str(test_user["id"]),
        expires_delta=timedelta(hours=1),
        permissions=["read", "write", "delete"],
        roles=["admin"],
    )
    return token


@pytest_asyncio.fixture
async def security_user_token(test_user: dict, db: AsyncSession) -> str:
    """
    Create security role token.

    Creates an access token for the test user with security role.

    Args:
        test_user: Test user fixture
        db: Database session

    Returns:
        str: JWT access token with security role
    """
    from app.core.security import create_access_token
    from datetime import timedelta

    token = create_access_token(
        subject=str(test_user["id"]),
        expires_delta=timedelta(hours=1),
        permissions=["read", "write"],
        roles=["security"],
    )
    return token


@pytest_asyncio.fixture
async def test_token_with_permissions(db: AsyncSession) -> str:
    """
    Create a user with broad read permissions and return a JWT for them.

    A real DB row is required so get_current_user's user lookup succeeds, and
    the token carries the read permissions needed by the members, properties,
    contributions, and payments list endpoints.
    """
    import uuid

    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    email = f"perm_{uuid.uuid4().hex[:8]}@example.com"
    user = User(
        email=email,
        password_hash=get_password_hash(TEST_USER_PASSWORD),
        first_name="Perm",
        last_name="User",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return create_access_token(
        subject=str(user.id),
        permissions=["members:read", "properties:read", "contributions:read", "payments:read"],
    )
