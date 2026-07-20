"""
Authentication endpoints.

This module provides the authentication API endpoints:
- POST /auth/login - Authenticate user and return tokens
- POST /auth/register - Register a new user
- POST /auth/refresh - Refresh access token using refresh token
- POST /auth/logout - Logout user (invalidate token)

All endpoints return responses in the standardized envelope format.
"""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import time

from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
    get_password_hash,
    decode_token,
    oauth2_scheme,
)
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.services.token_blacklist import blacklist_service

TOKEN_TYPE_BEARER = "bearer"  # nosec: false positive, this is token metadata
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
)

# ✅ NEW: Rate limiter for auth endpoints
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

# Create router for authentication endpoints
router = APIRouter()


@router.post("/login", response_model=LoginResponse)
@limiter.limit("5/minute")
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db),
    response: Response,  # ✅ NEW: Add Response to set cookies
) -> Any:
    """
    Authenticate user and return tokens.
    
    This endpoint:
    1. Finds the user by email
    2. Verifies the password
    3. Checks if the account is active
    4. Gets the user's permissions from their roles
    5. Creates access and refresh tokens
    6. Returns the tokens in the response
    
    The access token is short-lived (30 minutes) and used for
    authenticating API requests. The refresh token is longer-lived
    (7 days) and used to obtain new access tokens.
    
    Args:
        login_data: Login credentials (email and password)
        db: Database session
        
    Returns:
        LoginResponse with access token, refresh token, and expiry
        
    Raises:
        HTTPException: 401 if credentials are invalid or account disabled
    """
    # Find user by email
    result = await db.execute(select(User).where(User.email == login_data.email))
    user = result.scalar_one_or_none()
    
    # Check if user exists
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    # Verify password using bcrypt
    if not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    # Check if account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is disabled",
        )
    
    # Get user permissions from their roles
    from app.services.user import UserService
    user_service = UserService(db)
    permissions = await user_service.get_user_permissions(user.id)
    
    # Create JWT tokens
    access_token = create_access_token(
        subject=str(user.id),
        permissions=permissions,
    )
    refresh_token = create_refresh_token(subject=str(user.id))
    
    # ✅ NEW: Set secure HttpOnly cookies
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        secure=settings.COOKIE_SECURE if hasattr(settings, 'COOKIE_SECURE') else True,
        httponly=settings.COOKIE_HTTPONLY if hasattr(settings, 'COOKIE_HTTPONLY') else True,
        samesite=settings.COOKIE_SAMESITE if hasattr(settings, 'COOKIE_SAMESITE') else "strict",
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        secure=settings.COOKIE_SECURE if hasattr(settings, 'COOKIE_SECURE') else True,
        httponly=settings.COOKIE_HTTPONLY if hasattr(settings, 'COOKIE_HTTPONLY') else True,
        samesite=settings.COOKIE_SAMESITE if hasattr(settings, 'COOKIE_SAMESITE') else "strict",
        path="/",
    )
    
    return LoginResponse(
        success=True,
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": TOKEN_TYPE_BEARER,
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        },
        message="Login successful",
    )


@router.post("/register", response_model=RegisterResponse)
@limiter.limit("3/minute")
async def register(
    register_data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Register a new user.
    
    This endpoint:
    1. Checks if the email is already registered
    2. Creates a new user with hashed password
    3. Returns the user ID and email
    
    Note: The user is created with is_active=True and is_verified=False.
    Roles should be assigned separately by an administrator.
    
    Args:
        register_data: Registration data (email, password, names)
        db: Database session
        
    Returns:
        RegisterResponse with user ID and email
        
    Raises:
        HTTPException: 400 if email is already registered
    """
    from app.services.user import UserService
    user_service = UserService(db)
    
    # Check if user already exists
    existing_user = await user_service.get_by_email(register_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Create user
    user = await user_service.create(register_data)
    
    return RegisterResponse(
        success=True,
        data={"user_id": str(user.id), "email": user.email},
        message="User registered successfully",
    )


@router.post("/refresh", response_model=RefreshTokenResponse)
@limiter.limit("10/minute")
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Refresh access token.
    
    This endpoint:
    1. Validates the refresh token
    2. Checks that it's a refresh token (not access token)
    3. Checks if token is blacklisted
    4. Gets the user from the database
    5. Creates a new access token with current permissions
    
    Args:
        refresh_data: Refresh token from the request
        db: Database session
        
    Returns:
        RefreshTokenResponse with new access token
        
    Raises:
        HTTPException: 401 if token is invalid or user not found
    """
    from app.core.security import decode_token
    
    # Decode refresh token
    payload = decode_token(refresh_data.refresh_token)
    
    # ✅ NEW: Check if token is blacklisted
    if await blacklist_service.is_blacklisted(refresh_data.refresh_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )
    
    # Verify it's a refresh token
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )
    
    user_id = payload.get("sub")
    
    # Get user from database
    from app.services.user import UserService
    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or disabled",
        )
    
    # Get user permissions
    permissions = await user_service.get_user_permissions(user.id)
    
    # Create new access token
    access_token = create_access_token(
        subject=str(user.id),
        permissions=permissions,
    )
    
    return RefreshTokenResponse(
        success=True,
        data={
            "access_token": access_token,
            "token_type": TOKEN_TYPE_BEARER,
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        },
        message="Token refreshed successfully",
    )


@router.post("/logout")
async def logout(
    token: str = Depends(oauth2_scheme),
    response: Response = None,  # ✅ NEW: Add Response to clear cookies
) -> Any:
    """
    Logout user (invalidate token).
    
    This endpoint adds the token to a Redis blacklist so that
    subsequent requests with the same token are rejected.
    
    Args:
        token: Current access token
        response: FastAPI Response object for clearing cookies
        
    Returns:
        Success response
    """
    from app.core.security import decode_token
    
    try:
        # Decode token to get expiration
        payload = decode_token(token)
        
        # Calculate remaining seconds until expiration
        exp = payload.get("exp", 0)
        expires_in = max(0, int(exp - time.time()))
        
        # Add to blacklist with remaining expiration time
        await blacklist_service.blacklist_token(token, expires_in)
    except Exception as e:
        # Still return success even if blacklist fails
        # (prevents infinite logout loops)
        pass
    
    # ✅ NEW: Clear cookies
    if response:
        response.delete_cookie(key="access_token", path="/")
        response.delete_cookie(key="refresh_token", path="/")
    
    return {
        "success": True,
        "data": None,
        "message": "Logged out successfully",
    }
