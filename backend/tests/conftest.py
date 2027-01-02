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
from collections.abc import AsyncGenerator
from urllib.parse import urlparse

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.session import Base, get_db
from app.main import app

# Enforce strict Zero-Trust MFA posture during pytest regardless of local .env
settings.SKIP_PRIVILEGED_MFA_ENROLLMENT = False


def _ensure_test_rsa_keypair() -> None:
    """Populate ephemeral RS256 keys when CI/test runs without .env or certs/."""
    if settings.JWT_PRIVATE_KEY and settings.JWT_PUBLIC_KEY:
        return
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    settings.JWT_PRIVATE_KEY = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    settings.JWT_PUBLIC_KEY = (
        private_key.public_key()
        .public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        .decode("utf-8")
    )


_ensure_test_rsa_keypair()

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

# =========================================================================
# Test Database Configuration
# =========================================================================

TEST_DATABASE_NAME = "test_estate_db"
TEST_DATABASE_ROLE = "estate_test_runner"


def _validate_test_database_url(raw_url: str | None = None, *, is_ci: bool | None = None) -> str:
    """Require the dedicated local/CI test endpoint and restricted login role."""
    raw_url = raw_url or os.getenv("TEST_DATABASE_URL")
    if not raw_url:
        raise ValueError("TEST_DATABASE_URL is required; tests never fall back to DATABASE_URL.")

    if is_ci is None:
        is_ci = IS_CI_ENVIRONMENT

    try:
        parsed = urlparse(raw_url)
        target = (parsed.hostname, parsed.port)
    except ValueError:
        raise ValueError(
            "TEST_DATABASE_URL must target the dedicated test service and database "
            "using the restricted test role."
        ) from None

    allowed_targets = (
        {("127.0.0.1", 5432)}
        if is_ci
        else {
            ("127.0.0.1", 5433),
            ("127.0.0.1", 15433),
            ("postgres-test", 5432),
        }
    )
    if (
        parsed.scheme != "postgresql+asyncpg"
        or target not in allowed_targets
        or parsed.path != f"/{TEST_DATABASE_NAME}"
        or parsed.username != TEST_DATABASE_ROLE
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "TEST_DATABASE_URL must target the dedicated test service and database "
            "using the restricted test role."
        )
    return raw_url


def _strip_ssl_query(db_url: str) -> str:
    """Remove ssl/sslmode query params that break asyncpg connect kwargs."""
    if "://" not in db_url or "?" not in db_url:
        return db_url
    base, query = db_url.split("?", 1)
    kept = []
    for part in query.split("&"):
        key = part.split("=", 1)[0].lower()
        if key in {"ssl", "sslmode", "sslrootcert", "sslcert", "sslkey"}:
            continue
        if part:
            kept.append(part)
    return f"{base}?{'&'.join(kept)}" if kept else base


async def _verify_test_database(engine) -> None:
    """Refuse test DDL unless the database is empty and the role is restricted."""
    async with engine.connect() as conn, conn.begin():
        await conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        row = (await conn.exec_driver_sql("""
                SELECT current_database() AS database_name,
                       current_user AS role_name,
                       role.rolsuper AS is_superuser,
                       role.rolbypassrls AS bypasses_rls,
                       role.rolcreatedb AS can_create_databases,
                       role.rolcreaterole AS can_create_roles,
                       database.datdba = role.oid AS is_database_owner,
                       has_schema_privilege(current_user, 'public', 'CREATE')
                           AS can_create_tables,
                       (
                           SELECT count(*)::int
                           FROM pg_database AS other_database
                           WHERE other_database.datallowconn
                             AND other_database.datname NOT IN ('template0', 'template1')
                             AND other_database.datname <> current_database()
                             AND has_database_privilege(
                                 current_user, other_database.oid, 'CONNECT'
                             )
                       ) AS other_database_connections,
                       (
                           SELECT count(*)::int
                           FROM pg_class AS relation
                           JOIN pg_namespace AS namespace
                             ON namespace.oid = relation.relnamespace
                           WHERE namespace.nspname = 'public'
                             AND relation.relkind IN ('r', 'p')
                       ) AS existing_public_tables
                FROM pg_roles AS role
                JOIN pg_database AS database
                  ON database.datname = current_database()
                WHERE role.rolname = current_user
                """)).mappings().one_or_none()

    if row is None:
        raise RuntimeError("Unable to verify the configured test database role.")
    if row["database_name"] != TEST_DATABASE_NAME or row["role_name"] != TEST_DATABASE_ROLE:
        raise RuntimeError("The configured test database identity does not match the test target.")
    if (
        row["is_superuser"]
        or row["bypasses_rls"]
        or row["can_create_databases"]
        or row["can_create_roles"]
        or row["is_database_owner"]
        or not row["can_create_tables"]
        or row["other_database_connections"] != 0
        or row["existing_public_tables"] != 0
    ):
        raise RuntimeError(
            "The test database must be empty and accessible only through a restricted role "
            "with no elevated database privileges."
        )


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
    if AsyncSessionTest is None:
        raise RuntimeError("The restricted test database fixture is not initialized.")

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
async def setup_database(request):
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
    if request.node.get_closest_marker("no_database"):
        yield None
        return

    test_url = _strip_ssl_query(_validate_test_database_url())
    settings.DATABASE_URL = test_url
    engine_args = {"echo": True}
    test_engine = create_async_engine(test_url, **engine_args)
    AsyncSessionTest = async_sessionmaker(
        bind=test_engine,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    tables_created = False
    try:
        await _verify_test_database(test_engine)
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        tables_created = True

        app.dependency_overrides[get_db] = override_get_db
        yield AsyncSessionTest
    finally:
        try:
            if tables_created:
                async with test_engine.begin() as conn:
                    await conn.run_sync(Base.metadata.drop_all)
        finally:
            await test_engine.dispose()
            test_engine = None
            AsyncSessionTest = None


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
    import uuid

    from sqlalchemy import select

    from app.core.security import get_password_hash
    from app.models.user import Role, User, UserRole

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
    from datetime import timedelta

    from app.core.security import create_access_token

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
    from datetime import timedelta

    from sqlalchemy import select

    from app.core.security import create_access_token
    from app.models.user import Role, UserRole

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
                "finance:write": True,
                "finance:reconcile": True,
                "reports:view": True,
                "settings:edit": True,
                "governance:access": True,
                "governance:manage": True,
                "security:view": True,
                "profile:view": True,
            },
        )
        db.add(role)
        await db.flush()

    existing = await db.execute(
        select(UserRole).where(UserRole.user_id == test_user["id"], UserRole.role_id == role.id)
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
    from datetime import timedelta

    from app.core.security import create_access_token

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

    from sqlalchemy import select

    from app.core.security import create_access_token, get_password_hash
    from app.models.user import Role, User, UserRole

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
                "finance:write": True,
                "finance:reconcile": True,
                "reports:view": True,
                "settings:edit": True,
                "governance:access": True,
                "governance:manage": True,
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
        permissions=["members:read", "properties:read", "contributions:read", "payments:read"],
        mfa_authenticated=True,
    )
    await register_mfa_state_for(token)
    return token
