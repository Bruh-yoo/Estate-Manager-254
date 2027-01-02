"""
Authentication endpoints.

This module provides the authentication API endpoints:
- POST /auth/login - Authenticate user and return tokens
- POST /auth/register - Register a new user
- POST /auth/refresh - Refresh access token using refresh token
- POST /auth/logout - Logout user (invalidate token)

All endpoints return responses in the standardized envelope format.
"""

import hmac
import secrets
import time
from datetime import UTC
from typing import Any, Literal
from uuid import UUID

import structlog
from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db
from app.core.cache import CacheService, get_cache
from app.core.config import settings
from app.core.default_passwords import (
    clear_must_change_password,
    mark_must_change_if_default,
    password_change_status,
    record_password_change_prompt,
)
from app.core.deps import get_mfa_enrollment_user
from app.core.limiter import limiter
from app.core.password_policy import validate_password_against_nist_policy
from app.core.security import (
    assert_token_type,
    create_refresh_token,
    decrypt_sensitive_value,
    encrypt_sensitive_value,
    get_password_hash,
    oauth2_scheme,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    MFALoginRequest,
    MFARecoveryRequest,
    MFASetupResponse,
    MFAVerifyRequest,
    RefreshTokenRequest,
    RegisterRequest,
    RegisterResponse,
    WebAuthnLoginVerifyRequest,
    WebAuthnRegisterVerifyRequest,
)
from app.services.audit import AuditService
from app.services.mfa import MFAService
from app.services.mfa_state import mfa_state_service
from app.services.token_blacklist import blacklist_service
from app.services.webauthn import WebAuthnService

# In-process fallback for pending MFA setup secrets when Redis is unavailable.
_PENDING_MFA_SECRETS: dict[str, tuple[str, float]] = {}


def _refresh_has_verified_mfa(payload: dict[str, Any]) -> bool:
    """Return true only for refresh tokens carrying explicit MFA proof."""
    return payload.get("mfa_verified") is True


def _cookie_samesite() -> Literal["lax", "strict", "none"]:
    raw = settings.COOKIE_SAMESITE.lower()
    if raw == "lax":
        return "lax"
    if raw == "none":
        return "none"
    return "strict"


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Set HttpOnly auth cookies and a double-submit CSRF cookie."""
    samesite = _cookie_samesite()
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
    response.set_cookie(
        key="csrf_token",
        value=secrets.token_urlsafe(32),
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        secure=settings.COOKIE_SECURE,
        httponly=False,
        samesite=samesite,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    """Clear auth and CSRF cookies."""
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")
    response.delete_cookie(key="csrf_token", path="/")


logger = structlog.get_logger()

TOKEN_TYPE_BEARER = "bearer"  # nosec: false positive, this is token metadata

# Rate limiter is the application-wide shared instance (Redis-backed) imported
# from app.core.limiter above. Do NOT instantiate a second Limiter here — the
# decorators and app.state.limiter must reference the same object.

# Create router for authentication endpoints
router = APIRouter()
logger = structlog.get_logger(__name__)


@router.post("/login", response_model=LoginResponse)
@limiter.limit("30/minute")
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

    # Account lockout: deny while locked, then record failed attempts.
    # 5 failed attempts -> 15-minute lockout. Counters reset on success.
    from datetime import datetime, timedelta

    now = datetime.now(UTC)
    locked_until = getattr(user, "locked_until", None)
    if locked_until is not None:
        locked = locked_until if locked_until.tzinfo else locked_until.replace(tzinfo=UTC)
        if locked > now:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account locked due to too many failed login attempts. Try again later.",
            )

    # Apply tenant scope before audit writes and subsequent database operations.
    from app.core.deps import bind_user_rls_context

    await bind_user_rls_context(db, user)

    # Verify password using bcrypt
    if not verify_password(login_data.password, user.password_hash):
        attempts = int(getattr(user, "failed_login_attempts", 0) or 0) + 1
        user.failed_login_attempts = attempts
        if attempts >= 5:
            user.locked_until = now + timedelta(minutes=15)
            logger.warning("login_account_locked", user_id=str(user.id), attempts=attempts)
        else:
            logger.warning("login_failed_invalid_password", user_id=str(user.id))
        try:
            await AuditService.log_action(
                db=db,
                action="auth.account_locked" if attempts >= 5 else "auth.login_failed",
                user_id=user.id,
                resource_type="user",
                resource_id=str(user.id),
                new_values={"attempts": attempts, "locked": attempts >= 5},
                request=request,
                risk_score=0.8 if attempts >= 5 else 0.4,
            )
        except Exception as exc:
            logger.error(
                "auth_audit_write_failed",
                action="auth.login_failed",
                error=type(exc).__name__,
            )
        await db.commit()
        if attempts >= 5:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account locked due to too many failed login attempts. Try again later.",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    # Successful login resets the lockout counters.
    user.failed_login_attempts = 0
    user.locked_until = None
    mark_must_change_if_default(user, login_data.password)
    await db.flush()

    # Check if account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is disabled",
        )

    # Verify user permissions / roles before checking MFA enforcement
    privileged_roles = {"superadmin", "admin", "finance", "board", "security"}
    user_roles = {r.role.name for r in user.roles}
    is_privileged = bool(user_roles & privileged_roles)

    if user.mfa_enabled:
        from app.core.security import create_mfa_token

        await db.commit()
        mfa_token = create_mfa_token(str(user.id), estate_id=user.estate_id)
        return LoginResponse(
            success=True,
            data={
                "mfa_required": True,
                "mfa_token": mfa_token,
                **password_change_status(user),
            },
            message="MFA required",
        )
    elif is_privileged and not settings.SKIP_PRIVILEGED_MFA_ENROLLMENT:
        # Block access until MFA is enrolled
        from app.core.security import create_mfa_token

        await db.commit()
        mfa_token = create_mfa_token(str(user.id), estate_id=user.estate_id)
        return LoginResponse(
            success=True,
            data={
                "mfa_enrollment_required": True,
                "mfa_token": mfa_token,
                **password_change_status(user),
            },
            message="MFA enrollment required for privileged accounts",
        )

    from app.services.session_tokens import create_access_token_for_user

    pwd_flags = record_password_change_prompt(user)
    await db.commit()

    # Password-only login is an authenticated session but is not evidence that
    # a second factor was completed. Privileged accounts must use the MFA routes.
    access_token = await create_access_token_for_user(
        db, user, mfa_authenticated=False, mfa_verified=False
    )
    refresh_token = create_refresh_token(
        subject=str(user.id), mfa_authenticated=False, estate_id=user.estate_id
    )

    _set_auth_cookies(response, access_token, refresh_token)

    return LoginResponse(
        success=True,
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": TOKEN_TYPE_BEARER,
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            **pwd_flags,
        },
        message=(
            "Login successful — please change your temporary password"
            if pwd_flags.get("must_change_password")
            else "Login successful"
        ),
    )


@router.get("/session", response_model=LoginResponse)
async def get_session(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Return the active cookie session user and linked estate profile."""
    from app.services.estate import EstateService
    from app.services.user import UserService

    user_service = UserService(db)
    permissions = await user_service.get_user_permissions(current_user.id)
    roles = [r.role.name for r in current_user.roles]

    estate_data = None
    if current_user.estate_id:
        estate_service = EstateService(db)
        estate = await estate_service.get_by_id(current_user.estate_id)
        if estate:
            estate_data = estate_service.to_profile(estate).model_dump()

    return LoginResponse(
        success=True,
        data={
            "user": {
                "id": str(current_user.id),
                "email": current_user.email,
                "first_name": current_user.first_name,
                "last_name": current_user.last_name,
                "permissions": permissions,
                "roles": roles,
                "estate_id": current_user.estate_id,
            },
            "estate": estate_data,
            **password_change_status(current_user),
        },
        message="Session active",
    )


@router.post("/change-password", response_model=LoginResponse)
@limiter.limit("10/minute")
async def change_password(
    request: Request,
    body: ChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Change password while authenticated; clears temporary-password flags."""
    if not verify_password(body.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    ok, reason = await validate_password_against_nist_policy(
        body.new_password,
        has_mfa=bool(getattr(current_user, "mfa_enabled", False)),
        email=current_user.email,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=reason or "Password does not meet security policy",
        )

    current_user.password_hash = get_password_hash(body.new_password)
    clear_must_change_password(current_user)
    try:
        await AuditService.log_action(
            db=db,
            action="auth.password_changed",
            user_id=current_user.id,
            resource_type="user",
            resource_id=str(current_user.id),
            request=request,
            risk_score=0.3,
        )
    except Exception as exc:
        logger.error(
            "auth_audit_write_failed",
            action="auth.password_changed",
            error=type(exc).__name__,
        )
    await db.commit()

    return LoginResponse(
        success=True,
        data=password_change_status(current_user),
        message="Password updated successfully",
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

    ok, reason = await validate_password_against_nist_policy(
        register_data.password,
        has_mfa=False,
        email=register_data.email,
        first_name=register_data.first_name,
        last_name=register_data.last_name,
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=reason or "Password does not meet security policy",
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

    from app.core.security import create_refresh_token, decode_token
    from app.services.token_blacklist import blacklist_service

    # Decode refresh token
    try:
        payload = decode_token(refresh_data.refresh_token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        ) from None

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

    # Session revocation (logout / logout-all / RTR reuse): refresh tokens
    # issued at or before the revocation marker must fail. A fresh login
    # after the marker carries a newer iat and may refresh normally.
    issued_at = payload.get("iat")
    if user_id and await blacklist_service.is_user_revoked(user_id, issued_at=issued_at):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User sessions have been revoked",
        )

    # Bind the signed tenant scope before resolving the refresh-token subject.
    from app.core.deps import bind_token_rls_context

    await bind_token_rls_context(db, payload)

    # Blacklist the used JTI
    if jti:
        await blacklist_service.blacklist_jti(jti, expires_in)

    mfa_verified = _refresh_has_verified_mfa(payload)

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

    from app.services.session_tokens import create_access_token_for_user

    role_names = {ur.role.name for ur in (user.roles or []) if ur.role}
    privileged_roles = {"superadmin", "admin", "finance", "board", "security"}
    if role_names.intersection(privileged_roles) and not mfa_verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA verification is required; sign in again",
        )

    new_access_token = await create_access_token_for_user(
        db,
        user,
        mfa_authenticated=mfa_verified,
        mfa_verified=mfa_verified,
    )
    new_refresh_token = create_refresh_token(
        subject=str(user.id),
        mfa_authenticated=mfa_verified,
        mfa_verified=mfa_verified,
        estate_id=user.estate_id,
    )

    _set_auth_cookies(response, new_access_token, new_refresh_token)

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
    logout_data: dict[str, str] | None = None,
    # FastAPI injects the Request/Response objects; the ``= None`` defaults
    # exist only to satisfy Python's argument-ordering rules.
    request: Request = None,  # type: ignore[assignment]
    response: Response = None,  # type: ignore[assignment]
) -> Any:
    """
    Logout user (invalidate token).

    This endpoint:
    1. Decodes the access token to extract its JTI and expiration
    2. Blacklists the access token JTI
    3. If a refresh token is provided in the request body, decodes it
       and blacklists its JTI as well (preventing refresh-after-logout)
    4. Revokes all user sessions via user_revoked mechanism
    5. Clears authentication cookies

    Args:
        token: Current access token (from Authorization header)
        logout_data: Optional dict containing 'refresh_token' for complete invalidation
        response: FastAPI Response object for clearing cookies

    Returns:
        Success response
    """
    from app.core.security import decode_token

    # Prefer an explicit refresh token in the request body; otherwise read the
    # HttpOnly cookie server-side (JS cannot read it to include it itself).
    refresh_token = logout_data.get("refresh_token") if logout_data else None
    if not refresh_token and request is not None:
        refresh_token = request.cookies.get("refresh_token")

    try:
        # Decode token to get expiration and JTI
        payload = decode_token(token)

        # Calculate remaining seconds until expiration
        exp = payload.get("exp", 0)
        expires_in = max(0, int(exp - time.time()))
        jti = payload.get("jti")
        user_id = payload.get("sub")

        # Blacklist access token JTI and clear MFA session state
        if jti:
            await blacklist_service.blacklist_jti(jti, expires_in)
            await mfa_state_service.clear_mfa_state(jti)

        # Blacklist the full token as well for immediate rejection
        await blacklist_service.blacklist_token(token, expires_in)

        # If refresh_token provided in body, decode and blacklist its JTI
        if refresh_token:
            try:
                refresh_payload = decode_token(refresh_token)
                refresh_jti = refresh_payload.get("jti")
                refresh_exp = refresh_payload.get("exp", 0)
                refresh_expires_in = max(0, int(refresh_exp - time.time()))

                if refresh_jti:
                    await blacklist_service.blacklist_jti(refresh_jti, refresh_expires_in)
            except Exception:
                # Refresh token may be invalid/expired; that's ok, access token is already invalidated
                pass

        # Revoke all user sessions (invalidates all refresh tokens for this user)
        if user_id:
            await blacklist_service.revoke_user_sessions(user_id)

    except Exception:
        # Still return success even if blacklist fails
        # (prevents infinite logout loops)
        pass

    # Clear cookies
    if response:
        _clear_auth_cookies(response)

    return {
        "success": True,
        "data": None,
        "message": "Logged out successfully",
    }


@router.post("/logout/all")
async def logout_all(
    current_user: User = Depends(get_current_user),
    # FastAPI injects the Response object; see logout() above.
    response: Response = None,  # type: ignore[assignment]
) -> Any:
    """
    Logout all sessions for the current user.

    Revokes all active sessions by marking the user as revoked in Redis.
    All tokens (access + refresh) for this user will be rejected on
    subsequent requests.

    Args:
        current_user: Authenticated user
        response: FastAPI Response object for clearing cookies

    Returns:
        Success response
    """
    # Revoke all sessions for this user
    await blacklist_service.revoke_user_sessions(str(current_user.id))

    # Clear cookies
    if response:
        _clear_auth_cookies(response)

    return {
        "success": True,
        "data": None,
        "message": "All sessions revoked successfully",
    }


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def mfa_setup(
    current_user: User = Depends(get_mfa_enrollment_user),
    cache: CacheService = Depends(get_cache),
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

    # Bind the issued TOTP secret to this user server-side so /mfa/verify
    # cannot accept an arbitrary client-chosen secret.
    stored = await cache.set_cached(f"mfa_setup:{current_user.id}", secret, ttl=600)
    if not stored:
        _PENDING_MFA_SECRETS[str(current_user.id)] = (secret, time.time() + 600)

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
    current_user: User = Depends(get_mfa_enrollment_user),
    db: AsyncSession = Depends(get_db),
    cache: CacheService = Depends(get_cache),
) -> Any:
    """
    Verify MFA code and enable it for the user.
    """
    if current_user.mfa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MFA is already enabled",
        )

    expected_secret = await cache.get_cached(f"mfa_setup:{current_user.id}")
    if not expected_secret:
        entry = _PENDING_MFA_SECRETS.get(str(current_user.id))
        if entry and entry[1] > time.time():
            expected_secret = entry[0]
    if not expected_secret or not hmac.compare_digest(str(expected_secret), verify_data.secret):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MFA setup session expired or secret mismatch; run /mfa/setup again",
        )

    if not MFAService.verify_totp(str(expected_secret), verify_data.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid MFA code",
        )

    # Enable MFA for user (encrypt TOTP seed at rest)
    current_user.mfa_enabled = True
    current_user.mfa_secret = encrypt_sensitive_value(str(expected_secret))
    current_user.pending_mfa_secret = None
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
    await cache.delete(f"mfa_setup:{current_user.id}")
    _PENDING_MFA_SECRETS.pop(str(current_user.id), None)

    return {
        "success": True,
        "message": "MFA enabled successfully",
        "data": {"backup_codes": raw_backup_codes},  # Show once to user
    }


@router.post("/mfa/login", response_model=LoginResponse)
@limiter.limit("10/minute")
async def mfa_login(
    request: Request,
    login_data: MFALoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Verify MFA code for login challenge.
    """
    from app.core.security import create_refresh_token, decode_token

    try:
        payload = decode_token(login_data.mfa_token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired MFA token",
        ) from None

    assert_token_type(payload, "mfa")

    from app.core.deps import bind_token_rls_context

    await bind_token_rls_context(db, payload)

    jti = payload.get("jti")
    if jti and await blacklist_service.is_jti_blacklisted(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA token already used or revoked",
        )

    user_id = payload.get("sub")

    # Get user
    from uuid import UUID

    from app.services.user import UserService

    user_service = UserService(db)
    try:
        user = await user_service.get_by_id(UUID(str(user_id)))
    except ValueError:
        user = None

    if not user or not user.is_active or not user.mfa_enabled or not user.mfa_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA not configured for this user",
        )

    from app.core.deps import bind_user_rls_context

    await bind_user_rls_context(db, user)

    # Verify code (decrypt stored TOTP seed if encrypted at rest)
    plaintext_secret = decrypt_sensitive_value(user.mfa_secret) or ""
    if not MFAService.verify_totp(plaintext_secret, login_data.code):
        try:
            await AuditService.log_action(
                db=db,
                action="auth.mfa_failed",
                user_id=user.id,
                resource_type="user",
                resource_id=str(user.id),
                request=request,
                risk_score=0.6,
            )
            await db.commit()
        except Exception as exc:
            logger.error(
                "auth_audit_write_failed",
                action="auth.mfa_failed",
                error=type(exc).__name__,
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid MFA code",
        )

    if jti:
        exp = payload.get("exp", 0)
        await blacklist_service.blacklist_jti(jti, max(60, int(exp - time.time())))

    from app.services.session_tokens import create_access_token_for_user

    pwd_flags = record_password_change_prompt(user)
    await db.commit()

    access_token = await create_access_token_for_user(
        db, user, mfa_authenticated=True, mfa_verified=True
    )
    refresh_token = create_refresh_token(
        subject=str(user.id),
        mfa_authenticated=True,
        mfa_verified=True,
        estate_id=user.estate_id,
    )

    _set_auth_cookies(response, access_token, refresh_token)

    return LoginResponse(
        success=True,
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            **pwd_flags,
        },
        message="MFA verification successful",
    )


@router.post("/mfa/recover", response_model=LoginResponse)
@limiter.limit("5/minute")
async def mfa_recover(
    request: Request,
    recovery_data: MFARecoveryRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Recover account using a one-time backup code.
    """
    from app.core.security import (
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
        ) from None

    assert_token_type(payload, "mfa")
    from app.core.deps import bind_token_rls_context

    await bind_token_rls_context(db, payload)

    jti = payload.get("jti")
    if jti and await blacklist_service.is_jti_blacklisted(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA token already used or revoked",
        )

    user_id = payload.get("sub")

    # Get user
    from uuid import UUID

    from app.services.user import UserService

    user_service = UserService(db)
    try:
        user = await user_service.get_by_id(UUID(str(user_id)))
    except ValueError:
        user = None

    if not user or not user.is_active or not user.mfa_enabled or not user.backup_codes:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Recovery not configured for this user",
        )

    from app.core.deps import bind_user_rls_context

    await bind_user_rls_context(db, user)

    # Verify backup code
    codes = user.backup_codes.get("codes", [])
    used_codes = user.backup_codes.get("used", [])

    match_found = False
    new_codes = []

    for hashed_code in codes:
        if not match_found and verify_password(recovery_data.backup_code, hashed_code):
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

    if jti:
        exp = payload.get("exp", 0)
        await blacklist_service.blacklist_jti(jti, max(60, int(exp - time.time())))

    # Update user backup codes
    user.backup_codes = {"codes": new_codes, "used": used_codes}

    from app.services.session_tokens import create_access_token_for_user

    access_token = await create_access_token_for_user(
        db, user, mfa_authenticated=True, mfa_verified=True
    )
    refresh_token = create_refresh_token(
        subject=str(user.id),
        mfa_authenticated=True,
        mfa_verified=True,
        estate_id=user.estate_id,
    )

    _set_auth_cookies(response, access_token, refresh_token)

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
    current_user: User = Depends(get_mfa_enrollment_user),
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
    current_user: User = Depends(get_mfa_enrollment_user),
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
        raise HTTPException(status_code=400, detail=type(e).__name__) from e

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

    from sqlalchemy.orm.attributes import flag_modified

    current_user.webauthn_credentials = [
        *(current_user.webauthn_credentials or []),
        new_credential,
    ]
    flag_modified(current_user, "webauthn_credentials")
    current_user.mfa_enabled = True
    if not current_user.mfa_type:
        current_user.mfa_type = "webauthn"

    await db.flush()
    await db.commit()
    await cache.delete(f"webauthn_reg:{current_user.id}")

    return {"success": True, "message": "Passkey registered successfully"}


@router.post("/webauthn/login/options")
@limiter.limit("10/minute")
async def webauthn_login_options(
    request: Request,
    mfa_token: str | None = Query(None),
    body: dict[str, Any] | None = Body(None),
    db: AsyncSession = Depends(get_db),
    cache: CacheService = Depends(get_cache),
) -> Any:
    """Get WebAuthn login options."""
    from app.core.security import decode_token

    resolved_mfa_token = mfa_token or (body.get("mfa_token") if isinstance(body, dict) else None)
    if not resolved_mfa_token:
        raise HTTPException(status_code=400, detail="mfa_token is required")

    try:
        payload = decode_token(resolved_mfa_token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token") from None

    assert_token_type(payload, "mfa")
    from app.core.deps import bind_token_rls_context

    await bind_token_rls_context(db, payload)

    jti = payload.get("jti")
    if jti and await blacklist_service.is_jti_blacklisted(jti):
        raise HTTPException(status_code=401, detail="MFA token already used or revoked")

    user_id_raw = payload.get("sub")
    try:
        user_id = UUID(str(user_id_raw))
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token subject") from None

    from app.services.user import UserService

    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or disabled")

    options = WebAuthnService.get_authentication_options(
        existing_credentials=user.webauthn_credentials or []
    )

    # Store challenge
    await cache.set_cached(f"webauthn_login:{user_id}", options["challenge"], ttl=300)
    return options


@router.post("/webauthn/login/verify", response_model=LoginResponse)
@limiter.limit("10/minute")
async def webauthn_login_verify(
    request: Request,
    verify_data: WebAuthnLoginVerifyRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    cache: CacheService = Depends(get_cache),
) -> Any:
    """Verify WebAuthn login assertion."""
    from app.core.security import create_refresh_token, decode_token

    try:
        payload = decode_token(verify_data.mfa_token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token") from None

    assert_token_type(payload, "mfa")
    from app.core.deps import bind_token_rls_context

    await bind_token_rls_context(db, payload)

    jti = payload.get("jti")
    if jti and await blacklist_service.is_jti_blacklisted(jti):
        raise HTTPException(status_code=401, detail="MFA token already used or revoked")

    user_id_raw = payload.get("sub")
    try:
        user_id = UUID(str(user_id_raw))
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token subject") from None

    challenge = await cache.get_cached(f"webauthn_login:{user_id}")
    if not challenge:
        raise HTTPException(status_code=400, detail="Challenge expired or not found")

    from app.services.user import UserService

    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)

    # Find credential
    credential_id = verify_data.response["id"]
    if not user or not user.is_active or not user.webauthn_credentials:
        raise HTTPException(status_code=401, detail="No active credentials found")

    from app.core.deps import bind_user_rls_context

    await bind_user_rls_context(db, user)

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
        raise HTTPException(status_code=400, detail=type(e).__name__) from e

    if jti:
        exp = payload.get("exp", 0)
        await blacklist_service.blacklist_jti(jti, max(60, int(exp - time.time())))

    # Update sign count on a fresh list so SQLAlchemy persists JSON mutation
    from sqlalchemy.orm.attributes import flag_modified

    updated_credentials = []
    for item in user.webauthn_credentials or []:
        if item.get("id") == credential_id:
            updated = dict(item)
            updated["sign_count"] = verification.new_sign_count
            updated_credentials.append(updated)
        else:
            updated_credentials.append(item)
    user.webauthn_credentials = updated_credentials
    flag_modified(user, "webauthn_credentials")

    from app.services.session_tokens import create_access_token_for_user

    access_token = await create_access_token_for_user(
        db, user, mfa_authenticated=True, mfa_verified=True
    )
    refresh_token = create_refresh_token(
        subject=str(user.id),
        mfa_authenticated=True,
        mfa_verified=True,
        estate_id=user.estate_id,
    )

    _set_auth_cookies(response, access_token, refresh_token)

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
