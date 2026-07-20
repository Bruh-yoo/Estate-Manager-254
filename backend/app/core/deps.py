"""
Authentication and authorization dependencies.

This module provides FastAPI dependencies for:
- JWT token validation and user loading
- RBAC permission checking
- Role-based access control

These dependencies are used in route handlers to secure endpoints.
They automatically validate tokens and load user information.
"""

from typing import List, Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token, oauth2_scheme
from app.db.session import get_db
from app.models.user import User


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
    
    # Extract user ID from token subject claim
    user_id: str = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: no subject",
        )
    
    # Load user from database
    result = await db.execute(select(User).where(User.id == UUID(user_id)))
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
    Dependency factory that checks if user has required roles.
    
    This creates a dependency that validates the JWT token contains
    all the required roles. If any role is missing, a 403 Forbidden
    error is raised.
    
    Roles are stored in the JWT token payload and represent the
    user's role assignments (e.g., "admin", "finance", "board").
    
    Note: This function expects roles to be in the token payload.
    The current implementation stores permissions, not roles.
    You may need to modify the token creation to include roles.
    
    Usage in route handlers:
        @app.get("/finance")
        async def finance_route(
            _ = Depends(require_roles("finance", "admin"))
        ):
            return {"message": "Finance access granted"}
    
    Args:
        *required_roles: Variable list of required role strings
        
    Returns:
        A FastAPI dependency that validates roles
    """
    async def role_checker(
        token: str = Depends(oauth2_scheme),
    ) -> List[str]:
        """
        Check that the user has all required roles.
        
        Args:
            token: JWT token from OAuth2PasswordBearer
            
        Returns:
            List of user roles (for potential use in handler)
            
        Raises:
            HTTPException: 403 if any required role is missing
        """
        payload = decode_token(token)
        user_roles: List[str] = payload.get("roles", [])
        
        # Check if user has all required roles
        missing_roles = [
            role for role in required_roles 
            if role not in user_roles
        ]
        
        if missing_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required roles: {', '.join(missing_roles)}",
            )
        
        return user_roles
    
    return role_checker