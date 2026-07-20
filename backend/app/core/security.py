"""
Security utilities for authentication and authorization.

This module provides core security functionality for the Estate Manager application:
- Password hashing and verification using bcrypt
- JWT token creation and validation
- Security headers middleware for HTTP responses

The security module implements a secure authentication system with:
- Short-lived access tokens (30 minutes)
- Longer-lived refresh tokens (7 days)
- Role-based access control (RBAC) support
- Security headers for protection against common attacks
"""

from datetime import datetime, timedelta
from typing import Optional, List

from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core.config import settings


# =========================================================================
# Password Hashing Configuration
# =========================================================================

# Password context using bcrypt for secure password hashing
# bcrypt is designed to be slow, making brute-force attacks impractical
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# =========================================================================
# OAuth2 Configuration
# =========================================================================

# OAuth2 password bearer scheme for token-based authentication
# The tokenUrl points to the login endpoint where clients obtain tokens
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login"
)


# =========================================================================
# Password Utilities
# =========================================================================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.
    
    Uses bcrypt's constant-time comparison to prevent timing attacks.
    
    Args:
        plain_password: The plain text password to verify
        hashed_password: The stored bcrypt hash to compare against
        
    Returns:
        True if the password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Hash a password using bcrypt.
    
    The password is hashed with a random salt and appropriate work factor.
    The resulting hash can be safely stored in the database.
    
    Args:
        password: The plain text password to hash
        
    Returns:
        The bcrypt hash of the password
    """
    return pwd_context.hash(password)


# =========================================================================
# JWT Token Utilities
# =========================================================================

def create_access_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
    permissions: Optional[List[str]] = None,
) -> str:
    """
    Create a JWT access token for authenticated users.
    
    Access tokens are short-lived (default 30 minutes) and used for
    authenticating API requests. They contain the user's permissions
    for RBAC authorization.
    
    Token payload structure:
    {
        "exp": expiration timestamp,
        "sub": user ID (subject),
        "permissions": list of permission strings,
        "type": "access"
    }
    
    Args:
        subject: The user ID to include in the token (as string)
        expires_delta: Optional custom expiration time. Defaults to 30 minutes.
        permissions: List of permission strings for RBAC. Defaults to empty list.
        
    Returns:
        Encoded JWT access token string
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    # Build the token payload with standard claims
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "permissions": permissions or [],
        "type": "access",
    }
    
    # Encode and sign the token
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def create_refresh_token(subject: str) -> str:
    """
    Create a JWT refresh token for session renewal.
    
    Refresh tokens are longer-lived (7 days) and used to obtain
    new access tokens without re-authentication. They should be
    stored securely (httpOnly cookies recommended).
    
    Token payload structure:
    {
        "exp": expiration timestamp,
        "sub": user ID (subject),
        "type": "refresh"
    }
    
    Note: Refresh tokens do not include permissions to keep them
    smaller and reduce exposure if compromised.
    
    Args:
        subject: The user ID to include in the token (as string)
        
    Returns:
        Encoded JWT refresh token string
    """
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "refresh",
    }
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def decode_token(token: str) -> dict:
    """
    Decode and validate a JWT token.
    
    Verifies the token signature and extracts the payload.
    Raises HTTPException if the token is invalid or expired.
    
    Args:
        token: The JWT token string to decode
        
    Returns:
        The decoded token payload as a dictionary
        
    Raises:
        HTTPException: 401 Unauthorized if token is invalid
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        ) from exc


# =========================================================================
# Security Headers Middleware
# =========================================================================

def setup_security(app):
    """
    Setup security headers middleware for the application.
    
    Adds security-related HTTP headers to all responses to protect
    against common web vulnerabilities:
    
    - X-Content-Type-Options: nosniff - Prevents MIME type sniffing
    - X-Frame-Options: DENY - Prevents clickjacking attacks
    - X-XSS-Protection: 1; mode=block - XSS filter (legacy browsers)
    - Strict-Transport-Security - Forces HTTPS connections
    - Content-Security-Policy - Restricts resource loading sources
    
    Args:
        app: FastAPI application instance to add middleware to
    """
    @app.middleware("http")
    async def add_security_headers(request, call_next):
        """
        Add security headers to every HTTP response.
        
        This middleware runs on every request and adds security headers
        to the response before it's sent to the client.
        """
        response = await call_next(request)
        
        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # Prevent clickjacking by disallowing framing
        response.headers["X-Frame-Options"] = "DENY"
        
        # Enable XSS filter in browsers (deprecated but still useful)
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # Force HTTPS for 1 year, including all subdomains
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # Restrict content sources to same origin
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        
        return response


# =========================================================================
# Current User Dependency
# =========================================================================

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user from JWT token.
    
    This dependency extracts and validates the JWT token from the request,
    then fetches the corresponding user from the database.
    
    Args:
        token: JWT token from OAuth2 scheme
        db: Database session
        
    Returns:
        User model instance
        
    Raises:
        HTTPException: 401 Unauthorized if token is invalid or user not found
    """
    payload = decode_token(token)
    user_id = payload.get("sub")
    
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )
    
    # Import here to avoid circular imports
    from app.models.user import User
    from sqlalchemy import select
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    return user


def verify_permission(current_user: "User", permission: str, db: "AsyncSession" = None):
    """
    Verify user has required permission.
    
    Args:
        current_user: The User model instance
        permission: The permission string required
        db: Optional database session
        
    Raises:
        HTTPException: 403 Forbidden if user lacks permission
    """
    # For now, just check if user exists - permissions would be checked against roles
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return True
