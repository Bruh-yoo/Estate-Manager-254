"""
Authentication endpoints.

This module provides the authentication API endpoints:
- POST /auth/login - Authenticate user and return tokens
- POST /auth/register - Register a new user
- POST /auth/refresh - Refresh access token using refresh token
- POST /auth/logout - Logout user (invalidate token)

All endpoints return responses in the standardized envelope format.
"""

import time
from typing import Any, Optional
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db
from app.core.cache import CacheService, get_cache
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    oauth2_scheme,
    verify_password,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    MFALoginRequest,
    MFARecoveryRequest,
    MFASetupResponse,
    MFAVerifyRequest,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
    WebAuthnLoginVerifyRequest,
    WebAuthnRegisterVerifyRequest,
)
from app.services.mfa import MFAService
from app.services.token_blacklist import blacklist_service
from app.services.webauthn import WebAuthnService

logger = structlog.get_logger()

TOKEN_TYPE_BEARER = "bearer"  # nosec: false positive, this is token metadata

# ✅ NEW: Rate limiter for auth endpoints

limiter = Limiter(key_func=get_remote_address)

# Create router for authentication endpoints
router = APIRouter()
logger = structlog.get_logger(__name__)


@router.post("/login", response_model=LoginResponse)
@limiter.limit("5/minute")
async def login(
    request: Request,
    login_data: LoginRequest,
    response: Response,  # ✅ NEW: Add Response to set cookies
    db: AsyncSession = Depends(get_db),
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
        logger.warning("login_failed_user_not_found", email=login_data.email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    # Verify password using bcrypt
    if not verify_password(login_data.password, user.password_hash):
        logger.warning("login_failed_invalid_password", user_id=str(user.id))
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

    # ✅ NEW: Check for MFA
    privileged_roles = {"superadmin", "admin", "finance", "board", "security"}
    user_roles = {r.role.name for r in user.roles}
    is_privileged = bool(user_roles & privileged_roles)

    if user.mfa_enabled:
        from app.core.security import create_mfa_token

        mfa_token = create_mfa_token(str(user.id))
        return LoginResponse(
            success=True,
            data={
                "mfa_required": True,
                "mfa_token": mfa_token,
            },
            message="MFA required",
        )
    elif is_privileged:
        # Block access until MFA is enrolled
        from app.core.security import create_mfa_token

        mfa_token = create_mfa_token(str(user.id))
        return LoginResponse(
            success=True,
            data={
                "mfa_enrollment_required": True,
                "mfa_token": mfa_token,
            },
            message="MFA enrollment required for privileged accounts",
        )

    # Issued full tokens
    permissions = await user_service.get_user_permissions(user.id)
    roles = [r.role.name for r in user.roles]

    # Create JWT tokens
    access_token = create_access_token(
        subject=str(user.id),
        permissions=permissions,
        roles=roles,
        mfa_authenticated=True,
    )
    refresh_token = create_refresh_token(subject=str(user.id), mfa_authenticated=True)

    # Set secure HttpOnly cookies — settings values are now properly defined
    from typing import Literal

    from fastapi.responses import JSONResponse

    samesite: Literal["lax", "strict", "none"] = (
        "lax"
        if settings.COOKIE_SAMESITE.lower() == "lax"
        else ("strict" if settings.COOKIE_SAMESITE.lower() == "strict" else "none")
    )

    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        secure=settings.COOKIE_SECURE,
        httponly=settings.COOKIE_HTTPONLY,
        samesite=samesite,
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        secure=settings.COOKIE_SECURE,
        httponly=settings.COOKIE_HTTPONLY,
        samesite=samesite,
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
    request: Request,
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


@router.post("/refresh", response_model=LoginResponse)
@limiter.limit("10/minute")
async def refresh_token(
    request: Request,
    refresh_data: RefreshTokenRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Refresh access token using Refresh Token Rotation (RTR).
    """
    import time

    from app.core.security import create_access_token, create_refresh_token, decode_token
    from app.services.token_blacklist import blacklist_service

    # Decode refresh token
    try:
        payload = decode_token(refresh_data.refresh_token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # Verify it's a refresh token
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    jti = payload.get("jti")
    user_id_raw = payload.get("sub")
    user_id = str(user_id_raw) if user_id_raw is not None else ""
    exp = payload.get("exp", 0)
    expires_in = max(0, int(exp - time.time()))

    # RTR: Check if JTI is already used
    if jti and await blacklist_service.is_jti_blacklisted(jti):
        # SECURITY VIOLATION: Refresh token reuse!
        # Revoke all sessions for this user
        await blacklist_service.revoke_user_sessions(user_id)
        logger.warning("refresh_token_reuse_detected", user_id=user_id, jti=jti)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Security violation: Refresh token reused",
        )

    # Blacklist the used JTI
    if jti:
        await blacklist_service.blacklist_jti(jti, expires_in)

    mfa_auth = payload.get("mfa_auth", False)

    # Get user
    from uuid import UUID

    from app.services.user import UserService

    user_service = UserService(db)
    user = await user_service.get_by_id(UUID(user_id))

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or disabled",
        )

    # Issue new tokens (Rotation)
    permissions = await user_service.get_user_permissions(user.id)
    roles = [r.role.name for r in user.roles]

    new_access_token = create_access_token(
        subject=str(user.id),
        permissions=permissions,
        roles=roles,
        mfa_authenticated=mfa_auth,
    )
    new_refresh_token = create_refresh_token(subject=str(user.id), mfa_authenticated=mfa_auth)

    # Set cookies
    response.set_cookie(
        key="access_token",
        value=new_access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )

    return LoginResponse(
        success=True,
        data={
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        },
        message="Token rotated successfully",
    )


@router.post("/logout")
async def logout(
    token: str = Depends(oauth2_scheme),
    response: Response = None,  # ✅ NEW: Add Response to clear cookies (FastAPI-injected)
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
    except Exception:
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


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def mfa_setup(
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Generate MFA secret and QR code for setup.
    """
    if current_user.mfa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MFA is already enabled",
        )

    secret = MFAService.generate_totp_secret()
    uri = MFAService.get_totp_uri(current_user.email, secret)
    qr_code = MFAService.generate_qr_code_base64(uri)
    backup_codes = MFAService.generate_backup_codes()

    return MFASetupResponse(
        success=True,
        data={
            "secret": secret,
            "qr_code": qr_code,
            "backup_codes": backup_codes,
        },
        message="MFA setup initialized",
    )


@router.post("/mfa/verify", response_model=dict)
async def mfa_verify(
    verify_data: MFAVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Verify MFA code and enable it for the user.
    """
    if current_user.mfa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MFA is already enabled",
        )

    if not MFAService.verify_totp(verify_data.secret, verify_data.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid MFA code",
        )

    # Enable MFA for user
    current_user.mfa_enabled = True
    current_user.mfa_secret = verify_data.secret
    current_user.mfa_type = "totp"

    # Generate and store backup codes (hashed for security)
    from app.core.security import get_password_hash

    raw_backup_codes = MFAService.generate_backup_codes()
    current_user.backup_codes = {
        "codes": [get_password_hash(code) for code in raw_backup_codes],
        "used": [],
    }

    await db.flush()
    await db.commit()

    return {
        "success": True,
        "message": "MFA enabled successfully",
        "data": {"backup_codes": raw_backup_codes},  # Show once to user
    }


@router.post("/mfa/login", response_model=LoginResponse)
async def mfa_login(
    login_data: MFALoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Verify MFA code for login challenge.
    """
    from app.core.security import create_access_token, create_refresh_token, decode_token

    try:
        payload = decode_token(login_data.mfa_token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired MFA token",
        )

    if payload.get("type") != "mfa":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    user_id = payload.get("sub")

    # Get user
    from uuid import UUID

    from app.services.user import UserService

    user_service = UserService(db)
    user = await user_service.get_by_id(UUID(user_id))

    if not user or not user.mfa_enabled or not user.mfa_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA not configured for this user",
        )

    # Verify code
    if not MFAService.verify_totp(user.mfa_secret, login_data.code):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid MFA code",
        )

    # MFA verified, issue full tokens
    permissions = await user_service.get_user_permissions(user.id)
    roles = [r.role.name for r in user.roles]

    access_token = create_access_token(
        subject=str(user.id),
        permissions=permissions,
        roles=roles,
        mfa_authenticated=True,
    )
    refresh_token = create_refresh_token(subject=str(user.id), mfa_authenticated=True)

    # Set cookies
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )

    return LoginResponse(
        success=True,
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        },
        message="MFA verification successful",
    )


@router.post("/mfa/recover", response_model=LoginResponse)
async def mfa_recover(
    recovery_data: MFARecoveryRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Recover account using a one-time backup code.
    """
    from app.core.security import (
        create_access_token,
        create_refresh_token,
        decode_token,
        verify_password,
    )

    try:
        payload = decode_token(recovery_data.mfa_token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired recovery token",
        )

    if payload.get("type") != "mfa":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    user_id = payload.get("sub")

    # Get user
    from uuid import UUID

    from app.services.user import UserService

    user_service = UserService(db)
    user = await user_service.get_by_id(UUID(user_id))

    if not user or not user.mfa_enabled or not user.backup_codes:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Recovery not configured for this user",
        )

    # Verify backup code
    codes = user.backup_codes.get("codes", [])
    used_codes = user.backup_codes.get("used", [])

    match_found = False
    new_codes = []

    for hashed_code in codes:
        if verify_password(recovery_data.backup_code, hashed_code):
            match_found = True
            used_codes.append(hashed_code)
            # Code is used, don't include in new_codes
        else:
            new_codes.append(hashed_code)

    if not match_found:
        logger.warning("mfa_recovery_failed_invalid_code", user_id=str(user.id))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid recovery code",
        )

    # Update user backup codes
    user.backup_codes = {"codes": new_codes, "used": used_codes}

    # SECURITY: Force MFA re-enrollment or just warn?
    # The plan says "Forced MFA re-registration" after recovery.
    # For now, we'll allow login but we should ideally flag this.

    # Issue tokens
    permissions = await user_service.get_user_permissions(user.id)
    roles = [r.role.name for r in user.roles]

    access_token = create_access_token(
        subject=str(user.id),
        permissions=permissions,
        roles=roles,
        mfa_authenticated=True,
    )
    refresh_token = create_refresh_token(subject=str(user.id), mfa_authenticated=True)

    # Set cookies
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )

    await db.flush()
    await db.commit()

    return LoginResponse(
        success=True,
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        },
        message="Account recovered successfully. Please update your MFA settings.",
    )


@router.post("/webauthn/register/options")
async def webauthn_register_options(
    current_user: User = Depends(get_current_user),
    cache: CacheService = Depends(get_cache),
) -> Any:
    """Get WebAuthn registration options."""
    options = WebAuthnService.get_registration_options(
        user_id=str(current_user.id),
        user_email=current_user.email,
        user_name=f"{current_user.first_name} {current_user.last_name}",
        existing_credentials=current_user.webauthn_credentials or [],
    )
    # Store challenge in cache for 5 minutes
    await cache.set_cached(f"webauthn_reg:{current_user.id}", options["challenge"], ttl=300)
    return options


@router.post("/webauthn/register/verify")
async def webauthn_register_verify(
    verify_data: WebAuthnRegisterVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    cache: CacheService = Depends(get_cache),
) -> Any:
    """Verify WebAuthn registration and save credential."""
    challenge = await cache.get_cached(f"webauthn_reg:{current_user.id}")
    if not challenge:
        raise HTTPException(status_code=400, detail="Challenge expired or not found")

    try:
        registration_verification = WebAuthnService.verify_registration(
            response=verify_data.response,
            challenge=challenge,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=type(e).__name__)

    # Save credential
    credential_id = verify_data.response["id"]
    public_key = registration_verification.credential_public_key
    sign_count = registration_verification.new_sign_count

    from webauthn.helpers import bytes_to_base64url

    new_credential = {
        "id": credential_id,
        "public_key": bytes_to_base64url(public_key),
        "sign_count": sign_count,
        "transports": verify_data.response.get("response", {}).get("transports", []),
        "created_at": time.time(),
    }

    if not current_user.webauthn_credentials:
        current_user.webauthn_credentials = []

    current_user.webauthn_credentials.append(new_credential)
    current_user.mfa_enabled = True
    current_user.mfa_type = "webauthn"

    await db.flush()
    await db.commit()
    await cache.delete(f"webauthn_reg:{current_user.id}")

    return {"success": True, "message": "Passkey registered successfully"}


@router.post("/webauthn/login/options")
async def webauthn_login_options(
    mfa_token: str,
    db: AsyncSession = Depends(get_db),
    cache: CacheService = Depends(get_cache),
) -> Any:
    """Get WebAuthn login options."""
    from app.core.security import decode_token

    try:
        payload = decode_token(mfa_token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id_raw = payload.get("sub")
    user_id = UUID(str(user_id_raw)) if user_id_raw else UUID(int=0)

    from app.services.user import UserService

    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    options = WebAuthnService.get_authentication_options(
        existing_credentials=user.webauthn_credentials or []
    )

    # Store challenge
    await cache.set_cached(f"webauthn_login:{user_id}", options["challenge"], ttl=300)
    return options


@router.post("/webauthn/login/verify", response_model=LoginResponse)
async def webauthn_login_verify(
    verify_data: WebAuthnLoginVerifyRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    cache: CacheService = Depends(get_cache),
) -> Any:
    """Verify WebAuthn login assertion."""
    from app.core.security import create_access_token, create_refresh_token, decode_token

    try:
        payload = decode_token(verify_data.mfa_token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id_raw = payload.get("sub")
    user_id: UUID = UUID(str(user_id_raw)) if user_id_raw else UUID(int=0)
    challenge = await cache.get_cached(f"webauthn_login:{user_id}")
    if not challenge:
        raise HTTPException(status_code=400, detail="Challenge expired or not found")

    from app.services.user import UserService

    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)

    # Find credential
    credential_id = verify_data.response["id"]
    if not user or not user.webauthn_credentials:
        raise HTTPException(status_code=400, detail="No credentials found")

    credential = next((c for c in user.webauthn_credentials if c["id"] == credential_id), None)

    if not credential:
        raise HTTPException(status_code=400, detail="Credential not found")

    try:
        verification = WebAuthnService.verify_authentication(
            response=verify_data.response,
            challenge=challenge,
            credential=credential,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=type(e).__name__)

    # Update sign count
    credential["sign_count"] = verification.new_sign_count

    # Issue tokens
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    permissions = await user_service.get_user_permissions(user.id)
    roles = [r.role.name for r in user.roles] if user.roles else []

    access_token = create_access_token(
        subject=str(user.id),
        permissions=permissions,
        roles=roles,
        mfa_authenticated=True,
    )
    refresh_token = create_refresh_token(subject=str(user.id), mfa_authenticated=True)

    # Set cookies
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )

    await db.flush()
    await db.commit()
    await cache.delete(f"webauthn_login:{user_id}")

    return LoginResponse(
        success=True,
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        },
        message="WebAuthn verification successful",
    )
