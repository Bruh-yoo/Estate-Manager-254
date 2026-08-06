"""
Authentication and authorization dependencies.

This module provides FastAPI dependencies for:
- JWT token validation and user loading
- RBAC permission checking
- Role-based access control

These dependencies are used in route handlers to secure endpoints.
They automatically validate tokens and load user information.
"""

from typing import List, Union, Any
from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token, oauth2_scheme
from app.db.session import get_db
from app.models.user import User, UserRole


async def get_current_user(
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

    if user_id and await blacklist_service.is_user_revoked(user_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User sessions have been revoked",
        )

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: no subject",
        )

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

    # ✅ NEW: Zero Trust MFA Enforcement for Privileged Roles
    privileged_roles = {"superadmin", "admin", "finance", "board", "security"}
    user_roles = {r.role.name for r in user.roles}

    # If user has privileged role and has MFA enabled, they MUST be MFA-authenticated
    if (user_roles & privileged_roles) and user.mfa_enabled and not payload.get("mfa_auth", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MFA authentication required for privileged accounts",
        )

    return user


def require_permissions(*required_permissions: str):
    """
    Dependency factory that checks if user has required permissions.

    This creates a dependency that validates the JWT token contains
    all the required permissions. If any permission is missing,
    a 403 Forbidden error is raised.

    Permissions are stored in the JWT token payload and represent
    the user's capabilities (e.g., "members:read", "payments:create").

    Usage in route handlers:
        @app.get("/admin")
        async def admin_route(
            _ = Depends(require_permissions("admin:all"))
        ):
            return {"message": "Admin access granted"}

    Args:
        *required_permissions: Variable list of required permission strings

    Returns:
        A FastAPI dependency that validates permissions
    """
    async def permission_checker(
        token: str = Depends(oauth2_scheme),
    ) -> List[str]:
        """
        Check that the user has all required permissions.

        Args:
            token: JWT token from OAuth2PasswordBearer

        Returns:
            List of user permissions (for potential use in handler)

        Raises:
            HTTPException: 403 if any required permission is missing
        """
        payload = decode_token(token)
        user_permissions: List[str] = payload.get("permissions", [])

        # Check if user has all required permissions
        missing_permissions = [
            perm for perm in required_permissions
            if perm not in user_permissions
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
    """
    async def role_checker(
        token: str = Depends(oauth2_scheme),
    ) -> List[str]:
        """
        Check that the user has all required roles and MFA for privileged accounts.
        """
        payload = decode_token(token)
        user_roles: List[str] = payload.get("roles", [])
        mfa_auth = payload.get("mfa_auth", False)

        # Privileged roles that REQUIRE MFA
        privileged_roles = {"superadmin", "admin", "finance", "board", "security"}

        # Check if user has any privileged role
        user_privileged_roles = set(user_roles) & privileged_roles

        if user_privileged_roles and not mfa_auth:
            # Re-verify against database to be sure (Zero Trust)
            # This is handled by get_current_user, but require_roles is often used alone
            # For strict security, we force MFA if they have these roles in token.
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="MFA authentication required for privileged roles",
            )

        # superadmin bypass
        if "superadmin" in user_roles:
            return user_roles

        # Check if user has any of the required roles (OR logic)
        has_role = any(role in user_roles for role in required_roles)

        if not has_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required roles: {', '.join(required_roles)}",
            )

        return user_roles

    return role_checker


async def check_ownership(
    resource_owner_id: Union[UUID, str],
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


async def check_resource_ownership(
    resource_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    # model: Any = ...
) -> None:
    """
    Validate that the current user owns the resource or has admin privileges.
    This is a skeleton for fine-grained authorization.
    """
    # Logic depends on the specific resource model
    pass
