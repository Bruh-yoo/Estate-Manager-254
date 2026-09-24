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

def _ensure_test_database(db_url: str) -> None:
    """Create the test database if it doesn't exist (local dev only)."""
    try:
        from urllib.parse import urlparse
        parsed = urlparse(db_url)
        db_name = parsed.path.lstrip("/")
        host = parsed.hostname or "localhost"
        port = parsed.port or 5432
        user = parsed.username or "postgres"
        password = parsed.password or ""

        import subprocess
        import os

        env = os.environ.copy()
        env["PGPASSWORD"] = password

        # Check if database exists
        result = subprocess.run(
            ["psql", "-h", host, "-p", str(port), "-U", user, "-d", "postgres",
             "-tAc", f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'"],
            capture_output=True, text=True, env=env, timeout=10
        )

        if "1" not in result.stdout:
            # Create the database
            subprocess.run(
                ["psql", "-h", host, "-p", str(port), "-U", user, "-d", "postgres",
                 "-c", f"CREATE DATABASE {db_name}"],
                capture_output=True, text=True, env=env, timeout=10
            )
    except Exception:
        pass  # Best-effort; tests will fail with a clear error if DB is missing

_ensure_test_database(test_url)

# Engine and sessionmaker are initialized in setup_database fixture to ensure
def _ensure_test_database(db_url: str) -> None:
    """Create the test database if it doesn't exist (local dev only)."""
    try:
        from urllib.parse import urlparse
        import asyncpg

        parsed = urlparse(db_url)
        db_name = parsed.path.lstrip("/")
        # Connect to 'postgres' maintenance database to create test db
        maint_dsn = db_url.rsplit("/", 1)[0] + "/postgres"

        import asyncio
        async def _create():
            conn = await asyncpg.connect(datestr=maint_dsn.replace("postgresql+asyncpg://", "postgresql://"))
            try:
                exists = await conn.fetchval(
                    "SELECT 1 FROM pg_database WHERE datname = $1", db_name
                )
                if not exists:
                    await conn.execute(f'CREATE DATABASE "{db_name}"')
            finally:
                await conn.close()
        asyncio.get_event_loop().run_until_complete(_create())
    except Exception:
        pass  # Database creation is best-effort; tests will fail with a clear error if DB missing

_ensure_test_database(test_url)

# Engine and sessionmaker are initialized in setup_database fixture to ensure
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
    Create test user with 'member' role assigned.

    Creates a test user in the database for use in tests.
    The user is created with a known password for testing and
    assigned the 'member' role so DB-backed permission checks
    resolve correctly.

    Args:
        db: Database session

    Returns:
        dict with user id and email
    """
    from app.models.user import User, Role, UserRole
    from app.core.security import get_password_hash
    from sqlalchemy import select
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
    await db.flush()

    # Assign 'member' role so DB-backed permission checks work
    result = await db.execute(select(Role).where(Role.name == "member"))
    role = result.scalar_one_or_none()
    if role is None:
        role = Role(name="member", description="Regular member", is_system_role=True)
        db.add(role)
        await db.flush()
    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)
    return {"id": user.id, "email": user.email}


# =========================================================================
# Token Fixtures
# =========================================================================

async def register_mfa_state_for(token: str) -> None:
    """Register server-side MFA verification state for a privileged token.

    Production MFA enforcement requires the token JTI to exist in the
    server-side MFA state store (populated by a successful
    POST /auth/mfa/login or /auth/mfa/verify). Tests which issue privileged
    tokens directly must simulate that completed verification, otherwise
    get_current_user correctly rejects the token with 403.
    """
    from app.core.security import decode_token
    from app.services.mfa_state import mfa_state_service

    payload = decode_token(token)
    jti = payload.get("jti")
    if jti:
        await mfa_state_service.set_mfa_state(jti, str(payload.get("sub", "")))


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

    from app.models.user import Role, UserRole
    from sqlalchemy import select

    # Zero-Trust: require_roles resolves roles from the DATABASE, not from
    # JWT claims. Assign the admin role to this function-scoped test user so
    # DB-backed role checks resolve. (test_user is function-scoped, so this
    # grant does not leak into other tests.)
    result = await db.execute(select(Role).where(Role.name == "admin"))
    role = result.scalar_one_or_none()
    if role is None:
        role = Role(
            name="admin",
            description="Administrator",
            is_system_role=True,
            permissions={
                "admin": True,
                "members:read": True,
                "members:manage": True,
                "properties:read": True,
                "properties:manage": True,
                "contributions:read": True,
                "contributions:manage": True,
                "payments:read": True,
                "payments:manage": True,
                "finance:read": True,
                "reports:view": True,
                "settings:edit": True,
                "governance:access": True,
                "security:view": True,
                "profile:view": True,
            },
        )
        db.add(role)
        await db.flush()

    existing = await db.execute(
        select(UserRole).where(
            UserRole.user_id == test_user["id"], UserRole.role_id == role.id
        )
    )
    if existing.scalar_one_or_none() is None:
        db.add(UserRole(user_id=test_user["id"], role_id=role.id))
    await db.commit()

    token = create_access_token(
        subject=str(test_user["id"]),
        expires_delta=timedelta(hours=1),
        permissions=["read", "write", "delete"],
        roles=["admin"],
        mfa_authenticated=True,
    )
    await register_mfa_state_for(token)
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
        mfa_authenticated=True,
    )
    await register_mfa_state_for(token)
    return token


@pytest_asyncio.fixture
async def test_token_with_permissions(db: AsyncSession) -> str:
    """
    Create a user with broad read permissions and return a JWT for them.

    A real DB row is required so get_current_user's user lookup succeeds, and
    the token carries the read permissions needed by the members, properties,
    contributions, and payments list endpoints.

    The user is assigned roles with the appropriate permissions so that
    DB-backed permission checks (require_permissions) resolve correctly.
    """
    import uuid

    from app.models.user import User, Role, UserRole
    from app.core.security import get_password_hash, create_access_token
    from sqlalchemy import select

    email = f"perm_{uuid.uuid4().hex[:8]}@example.com"
    user = User(
        email=email,
        password_hash=get_password_hash(TEST_USER_PASSWORD),
        first_name="Perm",
        last_name="User",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    # Assign roles with required permissions for DB-backed checks.
    # We assign 'admin' role which has all permissions (see seed data).
    # This ensures tests pass both with JWT-claim checks AND DB-backed checks.
    result = await db.execute(select(Role).where(Role.name == "admin"))
    role = result.scalar_one_or_none()
    if role is None:
        role = Role(
            name="admin",
            description="Administrator",
            is_system_role=True,
            permissions={
                "admin": True,
                "members:read": True,
                "members:manage": True,
                "properties:read": True,
                "properties:manage": True,
                "contributions:read": True,
                "contributions:manage": True,
                "payments:read": True,
                "payments:manage": True,
                "finance:read": True,
                "reports:view": True,
                "settings:edit": True,
                "governance:access": True,
                "security:view": True,
                "profile:view": True,
            },
        )
        db.add(role)
        await db.flush()

    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)

    # Token carries permissions for backward compatibility with JWT-claim checks.
    # DB-backed checks will resolve from roles/permissions table.
    #
    # The user holds the 'admin' role, which is a PRIVILEGED role subject to
    # Zero-Trust MFA enforcement in get_current_user: the token must carry
    # mfa_auth=True AND its JTI must be registered server-side by a completed
    # MFA verification. Register that state here (mirroring the admin_token
    # fixture) to simulate a successful MFA login; without it the API
    # correctly answers 403 for every request.
    token = create_access_token(
        subject=str(user.id),
        permissions=["members:read", "properties:read",
                     "contributions:read", "payments:read"],
        mfa_authenticated=True,
    )
    await register_mfa_state_for(token)
    return token
