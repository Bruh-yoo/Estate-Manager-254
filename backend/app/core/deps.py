"""
Authentication and authorization dependencies.

This module provides FastAPI dependencies for:
- JWT token validation and user loading
- RBAC permission checking
- Role-based access control

These dependencies are used in route handlers to secure endpoints.
They automatically validate tokens and load user information.
"""

from typing import Any
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import assert_token_type, decode_token, oauth2_scheme
from app.db.session import (
    apply_rls_estate_context,
    get_db,
    get_privileged_db,
    set_rls_estate_id,
)
from app.models.user import User, UserRole


async def bind_user_rls_context(db: AsyncSession, user: User) -> None:
    """Apply the resolved user's tenant scope to the current transaction."""
    await apply_rls_estate_context(db, get_caller_estate_id(user))


async def bind_token_rls_context(db: AsyncSession, payload: dict) -> None:
    """Apply an authenticated token's estate claim before tenant user lookup."""
    estate_id = payload.get("estate_id")
    if estate_id is None:
        set_rls_estate_id(None)
        await apply_rls_estate_context(db, None)
        return
    try:
        resolved_estate_id = int(estate_id)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token estate scope",
        ) from exc
    await apply_rls_estate_context(db, resolved_estate_id)


async def get_current_user(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Validate JWT token and load user from database.

    This dependency:
    1. Extracts the JWT token from the Authorization header
    2. Checks if token is blacklisted (logged out)
    3. Decodes and validates the token signature
    4. Extracts the user ID from the token payload
    5. Loads the user from the database
    6. Verifies the user account is active

    If any step fails, a 401 Unauthorized error is raised.

    Usage in route handlers:
        @app.get("/protected")
        async def protected_route(user: User = Depends(get_current_user)):
            return {"user_id": user.id}

    Args:
        token: JWT token from OAuth2PasswordBearer
        db: Database session from get_db dependency

    Returns:
        User: The authenticated user object

    Raises:
        HTTPException: 401 if token is invalid, expired, or user not found
    """
    # ✅ NEW: Check if token is blacklisted
    from app.services.token_blacklist import blacklist_service

    if await blacklist_service.is_blacklisted(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )

    # Decode and validate the JWT token
    payload = decode_token(token)

    # ✅ NEW: Check JTI and User revocation
    jti = payload.get("jti")
    user_id = payload.get("sub")

    if jti and await blacklist_service.is_jti_blacklisted(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked (JTI)",
        )

    # Timestamp-based session revocation: reject tokens issued at or before
    # the revocation marker (logout/all, RTR reuse). A fresh login after the
    # marker carries a newer iat and is accepted; tokens with no iat claim
    # fail closed while a revocation is active.
    issued_at = payload.get("iat")
    if user_id and await blacklist_service.is_user_revoked(user_id, issued_at=issued_at):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User sessions have been revoked",
        )

    # Enforce access-token type on access-only APIs: reject other token types
    # (refresh, mfa, password_reset) that must never be used as Bearer here.
    assert_token_type(payload, "access")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: no subject",
        )

    # Apply a signed tenant claim before loading a tenant-protected user row.
    await bind_token_rls_context(db, payload)

    # Load user from database with roles
    result = await db.execute(
        select(User)
        .where(User.id == UUID(user_id))
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )
    user = result.scalar_one_or_none()

    # Verify user exists
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    # Verify user account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is disabled",
        )

    # Zero Trust MFA Enforcement for Privileged Roles (JWT claim + server-side state)
    # A privileged user MUST have completed MFA (mfa_auth=True in token) regardless
    # of whether they have enrolled yet. On top of the claim, the token JTI must
    # also be recorded server-side by a successful MFA verification
    # (mfa_state_service). A forged JWT carrying mfa_auth=true alone is NOT enough.
    privileged_roles = {"superadmin", "admin", "finance", "board", "security"}
    user_roles = {r.role.name for r in user.roles}

    if user_roles & privileged_roles:
        if not payload.get("mfa_auth", False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="MFA authentication required for privileged accounts",
            )
        from app.services.mfa_state import mfa_state_service

        if not jti or not await mfa_state_service.is_mfa_authenticated(jti):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="MFA session expired or not verified for this token",
            )

    # After 3 default-password login prompts, lock API to password-change only.
    if getattr(user, "must_change_password", False):
        from app.core.default_passwords import (
            DEFAULT_PASSWORD_PROMPT_LIMIT,
            path_allowed_during_forced_change,
        )

        prompts = int(getattr(user, "default_password_prompts", 0) or 0)
        if prompts >= DEFAULT_PASSWORD_PROMPT_LIMIT and not path_allowed_during_forced_change(
            request.url.path
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Password change required. You signed in with a temporary default "
                    "password; set a new password to continue."
                ),
            )

    # Bind PostgreSQL RLS session GUC for tenant-scoped users
    await bind_user_rls_context(db, user)

    return user


async def get_authorized_db(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Route verified superadmins to the privileged pool and all others to ordinary pool."""
    role_names = {r.role.name for r in (current_user.roles or []) if r.role}
    if "superadmin" not in role_names:
        yield db
        return

    from app.core.config import settings

    if not settings.SUPERADMIN_DATABASE_URL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Privileged database access is not configured",
        )

    async for privileged_session in get_privileged_db():
        yield privileged_session


async def require_privileged_db(
    current_user: User = Depends(get_current_user),
):
    """Yield a dedicated privileged PostgreSQL session only after superadmin MFA/RBAC checks."""
    from app.core.config import settings

    role_names = {r.role.name for r in (current_user.roles or []) if r.role}
    if "superadmin" not in role_names:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superadmin database access required",
        )
    if not settings.SUPERADMIN_DATABASE_URL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Privileged database access is not configured",
        )

    async for session in get_privileged_db():
        yield session


async def get_mfa_enrollment_user(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Authenticate an active user for MFA enrollment (/mfa/setup, /mfa/verify).

    Accepts either a full ``access`` token (validated via ``get_current_user``)
    or a short-lived ``mfa`` enrollment token returned by ``POST /auth/login``
    when ``mfa_enrollment_required=True``.
    """
    from app.services.token_blacklist import blacklist_service

    if await blacklist_service.is_blacklisted(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )
    payload = decode_token(token)
    if payload.get("type") == "mfa":
        jti = payload.get("jti")
        user_id = payload.get("sub")
        if jti and await blacklist_service.is_jti_blacklisted(jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="MFA token already used or revoked",
            )
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: no subject",
            )
        try:
            user_uuid = UUID(str(user_id))
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: malformed subject",
            ) from exc
        result = await db.execute(
            select(User)
            .where(User.id == user_uuid)
            .options(selectinload(User.roles).selectinload(UserRole.role))
        )
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or disabled",
            )

        # Bind tenant context before subsequent MFA enrollment DB writes.
        await bind_user_rls_context(db, user)
        return user

    return await get_current_user(request=request, token=token, db=db)


def require_permissions(*required_permissions: str):
    """
    Dependency factory that checks if user has required permissions.

    Permissions are resolved **server-side from the current database state**,
    not from a JWT permission claim. This prevents the "stale JWT permissions"
    problem where a user retains elevated access until token expiry after a
    permission or role has been revoked.

    Usage in route handlers:
        @app.post("/finance/gl-accounts")
        async def create_gl(
            _ = Depends(require_permissions("finance:write")),
            db: AsyncSession = Depends(get_db),
        ):
            ...

    Args:
        *required_permissions: Variable list of required permission strings

    Returns:
        A FastAPI dependency that validates DB-backed permissions
    """

    async def permission_checker(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> list[str]:
        """
        Check that the user has all required permissions **from the DB**.

        Args:
            current_user: Authenticated user (already loaded by get_current_user)
            db: Database session

        Returns:
            List of DB-resolved user permissions

        Raises:
            HTTPException: 403 if any required permission is missing
        """
        from app.services.user import UserService

        user_service = UserService(db)
        user_permissions = await user_service.get_user_permissions(current_user.id)

        # Superadmin wildcard — matches seed `*:all` and frontend `*:all` bypass.
        if "*:all" in user_permissions or "*" in user_permissions:
            return user_permissions

        missing_permissions = [
            perm for perm in required_permissions if perm not in user_permissions
        ]

        if missing_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permissions: {', '.join(missing_permissions)}",
            )

        return user_permissions

    return permission_checker


def require_roles(*required_roles: str):
    """
    Dependency factory that checks if user has required roles AND MFA if needed.

    Loads the user's roles from the database (via get_current_user) rather than
    reading from the JWT, because the JWT only carries permissions, not role names.
    This ensures Zero Trust server-side validation against the latest DB state.

    Usage:
        @app.get("/finance")
        async def finance_route(_ = Depends(require_roles("finance", "admin"))):
            ...
    """

    async def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> list[str]:
        # Collect role names from the user's loaded relationships (Zero Trust)
        user_role_names: list[str] = [ur.role.name for ur in (current_user.roles or []) if ur.role]

        # MFA enforcement is already handled in get_current_user for privileged roles.

        # Superadmin RBAC authorization is handled above; database access
        # is isolated by the dedicated privileged PostgreSQL role.

        # Check if user has any of the required roles (OR logic)
        has_role = any(role in user_role_names for role in required_roles)

        if not has_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required roles: {', '.join(required_roles)}",
            )

        return user_role_names

    return role_checker


async def check_ownership(
    resource_owner_id: UUID | str,
    user: User = Depends(get_current_user),
    allow_admin: bool = True,
) -> None:
    """
    Validate that the current user owns the resource or has admin privileges.
    """
    if str(user.id) == str(resource_owner_id):
        return

    if allow_admin:
        user_roles = {r.role.name for r in user.roles}
        if "superadmin" in user_roles or "admin" in user_roles:
            return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access denied: You do not own this resource",
    )


def assert_owner_or_privileged(user: User, owner_ids: list) -> None:
    """Sync ownership assertion for use inside endpoints after loading a row.

    Raises 403 unless the user owns the resource (id match against any of
    ``owner_ids``) or holds a privileged role. ``None`` owners never match.
    """
    user_id = str(getattr(user, "id", ""))
    for owner in owner_ids:
        if owner is not None and str(owner) == user_id:
            return
    # Only consult role assignments that are ALREADY loaded. This helper is
    # synchronous and may run against an async session, where triggering a
    # lazy load raises MissingGreenlet instead of the documented 403.
    # Fail closed: a user whose roles cannot be read is treated as
    # non-privileged (deny), never as privileged.
    role_names: set = set()
    try:
        from sqlalchemy import inspect as _sa_inspect

        _loaded_roles = _sa_inspect(user).dict.get("roles")
        if _loaded_roles is not None:
            role_names = {
                getattr(ur.role, "name", None)
                for ur in _loaded_roles
                if getattr(ur, "role", None) is not None
            }
    except Exception:
        role_names = set()
    if role_names & {"superadmin", "admin", "finance"}:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access denied: You do not own this resource",
    )


async def check_resource_ownership(
    resource_id: Any,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    model: Any = None,
    owner_field: str = "member_id",
    allow_admin: bool = True,
) -> Any:
    """Validate that the current user owns the resource or has admin privileges.

    Generic BOLA/IDOR guard used by Maintenance, Payments and Contributions
    detail/update/delete endpoints.

    Resolution order for ``owner_field``:
    1. Direct ``member_id``/``requested_by``/``user_id`` column on the row.
    2. ``member_id`` reached via a linked ``member`` relationship is NOT
       loaded here; instead callers may pass an explicit owner id through
       the legacy :func:`check_ownership` helper after loading the row.

    Admin bypass: users with ``superadmin``/``admin``/``finance`` roles pass.

    Args:
        resource_id: Primary key of the row to authorize.
        user: Authenticated user (from JWT).
        db: Database session.
        model: SQLAlchemy model class. Required — when omitted a 500 is
            raised so mis-wiring fails closed instead of open.
        owner_field: Column name holding the owner's id (UUID or member UUID).
        allow_admin: Whether privileged roles bypass the ownership check.

    Returns:
        The loaded ORM row when authorized.

    Raises:
        HTTPException: 404 when the row does not exist, 403 on cross-user
            access, 500 when no model was supplied.
    """
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authorization misconfiguration: model required",
        )
    result = await db.execute(select(model).where(model.id == resource_id))
    resource = result.scalar_one_or_none()
    if resource is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found",
        )
    if allow_admin:
        try:
            await db.refresh(user, attribute_names=["roles"])
        except Exception:
            pass
        role_names = {
            getattr(ur.role, "name", None)
            for ur in (getattr(user, "roles", None) or [])
            if getattr(ur, "role", None) is not None
        }
        if role_names & {"superadmin", "admin", "finance"}:
            return resource
    owner_value = getattr(resource, owner_field, None)
    # MaintenanceRequest rows carry both member_id and requested_by; accept either.
    candidates = [owner_value]
    for alt in ("member_id", "requested_by", "user_id"):
        if alt != owner_field:
            val = getattr(resource, alt, None)
            if val is not None:
                candidates.append(val)
    user_id = str(getattr(user, "id", ""))
    # A row linked to the caller's own member profile (members.id == users.id)
    # authorizes access even when member_id != user id column naming differs.
    if any(str(c) == user_id for c in candidates if c is not None):
        return resource
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access denied: You do not own this resource",
    )


def get_caller_estate_id(current_user: User) -> int | None:
    """Return the caller's own estate scope (User, then linked Member)."""
    estate_id = getattr(current_user, "estate_id", None)
    if estate_id is None:
        member = getattr(current_user, "member", None)
        estate_id = getattr(member, "estate_id", None) if member is not None else None
    return estate_id


def is_superadmin(user: User) -> bool:
    """Return True when the user holds the superadmin role."""
    role_names = {
        ur.role.name for ur in (getattr(user, "roles", None) or []) if getattr(ur, "role", None)
    }
    return "superadmin" in role_names


def get_request_estate_id(request: Any, current_user: User) -> int | None:
    """Resolve the tenant scope for list endpoints.

    Precedence:
    - Superadmin may pass ``?estate_id=`` to select any estate.
    - All other callers are locked to their own estate; a mismatched
      ``?estate_id=`` raises 403 (cross-tenant read vector closed).
    - Callers with no estate return ``None`` (fail-closed consumers must
      treat that as empty results, never as unscoped).
    """
    from fastapi import HTTPException

    caller_estate = get_caller_estate_id(current_user)
    requested: int | None = None
    try:
        qp = request.query_params.get("estate_id") if request is not None else None
        if qp is not None and str(qp) != "":
            requested = int(qp)
    except (ValueError, TypeError, AttributeError):
        requested = None

    if is_superadmin(current_user):
        return requested if requested is not None else caller_estate

    if requested is not None and (caller_estate is None or requested != caller_estate):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: cannot query another estate",
        )

    return caller_estate


def is_privileged(user: User) -> bool:
    """Return True when the user holds an estate-wide privileged role."""
    role_names = {
        ur.role.name for ur in (getattr(user, "roles", None) or []) if getattr(ur, "role", None)
    }
    return bool(role_names & {"superadmin", "admin", "finance"})


def is_staff(user: User) -> bool:
    """Return True when the user holds any operational/board/security staff role."""
    role_names = {
        ur.role.name for ur in (getattr(user, "roles", None) or []) if getattr(ur, "role", None)
    }
    return bool(role_names & {"superadmin", "admin", "finance", "board", "security"})


def apply_optional_estate_scope(query: Any, model: Any, current_user: User) -> Any:
    """Apply tenant isolation when the caller is scoped to an estate.

    Superadmins see all rows; estate-scoped callers only see their estate's rows;
    unscoped legacy callers (estate_id is None) only see unscoped rows.
    """
    if not hasattr(model, "estate_id") or is_superadmin(current_user):
        return query
    caller_estate = get_caller_estate_id(current_user)
    if caller_estate is None:
        return query.where(model.estate_id.is_(None))
    return query.where(model.estate_id == caller_estate)


def resolve_write_estate_id(
    current_user: User, requested_estate_id: int | None = None
) -> int | None:
    """Validate and resolve estate_id for create operations."""
    if requested_estate_id is not None:
        assert_same_estate(current_user, requested_estate_id)
        return requested_estate_id
    return get_caller_estate_id(current_user)


def apply_estate_filter(query: Any, model: Any, estate_id: int | None) -> Any:
    """Apply tenant isolation to a SELECT query when the model is scoped.

    Fail-closed: when ``estate_id`` is ``None``, return no rows rather than
    leaking every estate's data.
    """
    if not hasattr(model, "estate_id"):
        return query
    if estate_id is None:
        from sqlalchemy import false

        return query.where(false())
    return query.where(model.estate_id == estate_id)


def assert_same_estate(user: User, resource_estate_id: int | None) -> None:
    """Raise 403 unless the caller shares the resource's estate (or is superadmin)."""
    if is_superadmin(user):
        return
    if resource_estate_id is None:
        # Legacy unscoped rows: only superadmin may touch them beyond ownership.
        # Privileged/staff same-estate users still need a matching estate.
        caller = get_caller_estate_id(user)
        if caller is None and is_staff(user):
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: resource is not estate-scoped",
        )
    caller = get_caller_estate_id(user)
    if caller is None or caller != resource_estate_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: resource belongs to another estate",
        )
