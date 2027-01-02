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

import base64
import hashlib
import hmac
import uuid
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie
from typing import ClassVar

import jwt
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Header, HTTPException, Request, status
from fastapi.security.utils import get_authorization_scheme_param
from jwt.exceptions import PyJWTError
from passlib.context import CryptContext

from app.core.config import settings

# =========================================================================
# Password Hashing Configuration
# =========================================================================

# Password context using bcrypt for secure password hashing.
# Some environments pull a newer bcrypt release that is not compatible with
# the passlib backend in the current runtime. bcrypt >= 4.0 removed the
# __about__ module, which triggers an AttributeError inside passlib's
# _load_backend_mixin when the CryptContext constructor introspects the
# backend. We catch that here and fall back to PBKDF2-SHA256 so
# authentication still works even when bcrypt introspection fails.
try:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    _ = pwd_context.hash("build-verification")
except Exception:
    pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


# =========================================================================
# OAuth2 Configuration
# =========================================================================


class OAuth2PasswordBearerOrCookie:
    """Accept JWT from Authorization header or HttpOnly ``access_token`` cookie."""

    def __init__(self, token_url: str, cookie_name: str = "access_token") -> None:
        self.token_url = token_url
        self.cookie_name = cookie_name

    async def __call__(self, request: Request) -> str:
        authorization = request.headers.get("Authorization")
        if authorization:
            scheme, param = get_authorization_scheme_param(authorization)
            if scheme.lower() == "bearer" and param:
                return param

        cookie_token = request.cookies.get(self.cookie_name)
        if cookie_token:
            return cookie_token

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )


oauth2_scheme = OAuth2PasswordBearerOrCookie(token_url=f"{settings.API_V1_STR}/auth/login")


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
    result = pwd_context.verify(plain_password, hashed_password)
    return bool(result)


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
    result = pwd_context.hash(password)
    return str(result)


# =========================================================================
# Encryption-at-Rest Utilities (MFA secrets, OAuth tokens)
# =========================================================================

_ENC_PREFIX = "enc:v1:"


def _get_fernet() -> Fernet:
    """Derive a Fernet key from dedicated MFA_ENCRYPTION_KEY or SECRET_KEY."""
    material = (
        settings.MFA_ENCRYPTION_KEY
        or settings.SECRET_KEY
        or settings.JWT_PRIVATE_KEY
        or "estate-dev-fallback-key"
    )
    digest = hashlib.sha256(material.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_sensitive_value(plaintext: str | None) -> str | None:
    """Encrypt a sensitive string (e.g., TOTP seed) for database storage."""
    if not plaintext:
        return plaintext
    if plaintext.startswith(_ENC_PREFIX):
        return plaintext
    token = _get_fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")
    return f"{_ENC_PREFIX}{token}"


def decrypt_sensitive_value(stored: str | None) -> str | None:
    """Decrypt a value encrypted by :func:`encrypt_sensitive_value`.

    Legacy plaintext values (without the ``enc:v1:`` prefix) pass through
    unchanged so existing rows and test fixtures remain compatible.
    """
    if not stored or not stored.startswith(_ENC_PREFIX):
        return stored
    raw_token = stored[len(_ENC_PREFIX) :].encode("ascii")
    try:
        return _get_fernet().decrypt(raw_token).decode("utf-8")
    except InvalidToken as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to decrypt protected credential material",
        ) from exc


# =========================================================================
# JWT Token Utilities
# =========================================================================


def _jwt_key_id() -> str:
    """Return configured kid or a deterministic fingerprint of JWT_PUBLIC_KEY."""
    if settings.JWT_KEY_ID:
        return settings.JWT_KEY_ID
    key_material = (settings.JWT_PUBLIC_KEY or settings.JWT_PRIVATE_KEY or "").encode("utf-8")
    return hashlib.sha256(key_material).hexdigest()[:16]


def _encode_jwt(payload: dict) -> str:
    """Sign a JWT payload with the configured asymmetric private key and kid header."""
    signing_key = settings.JWT_PRIVATE_KEY
    if not signing_key:
        raise RuntimeError("JWT_PRIVATE_KEY must be set for asymmetric JWT signing")
    encoded_jwt = jwt.encode(
        payload,
        signing_key,
        algorithm=settings.JWT_ALGORITHM,
        headers={"kid": _jwt_key_id()},
    )
    return str(encoded_jwt)


def create_access_token(
    subject: str,
    expires_delta: timedelta | None = None,
    permissions: list[str] | None = None,
    roles: list[str] | None = None,
    mfa_authenticated: bool = False,
    device_id: str | None = None,
    estate_id: int | None = None,
    estate_code: str | None = None,
    email: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
) -> str:
    """Create a JWT access token for authenticated users using RS256."""
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode: dict[str, object] = {
        "exp": expire,
        "iat": int(datetime.now(UTC).timestamp()),
        "sub": str(subject),
        "permissions": permissions or [],
        "roles": roles or [],
        "mfa_auth": mfa_authenticated,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iss": "estatemanager.co.ke",
        "aud": "estatemanager-api",
    }

    if device_id:
        to_encode["device_id"] = device_id
    if estate_id is not None:
        to_encode["estate_id"] = estate_id
    if estate_code:
        to_encode["estate_code"] = estate_code
    if email:
        to_encode["email"] = email
    if first_name:
        to_encode["first_name"] = first_name
    if last_name:
        to_encode["last_name"] = last_name

    return _encode_jwt(to_encode)


def create_refresh_token(
    subject: str,
    mfa_authenticated: bool = False,
    mfa_verified: bool = False,
    device_id: str | None = None,
    estate_id: int | None = None,
) -> str:
    """Create a JWT refresh token with RS256."""
    expire = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode: dict[str, object] = {
        "exp": expire,
        "iat": int(datetime.now(UTC).timestamp()),
        "sub": str(subject),
        "mfa_auth": mfa_authenticated,
        "mfa_verified": mfa_verified,
        "type": "refresh",
        "jti": str(uuid.uuid4()),
        "iss": "estatemanager.co.ke",
        "aud": "estatemanager-api",
    }

    if device_id:
        to_encode["device_id"] = device_id
    if estate_id is not None:
        to_encode["estate_id"] = estate_id

    return _encode_jwt(to_encode)


def create_mfa_token(subject: str, estate_id: int | None = None) -> str:
    """Create a short-lived token for MFA challenge or enrollment."""
    expire = datetime.now(UTC) + timedelta(minutes=5)

    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "mfa",
        "jti": str(uuid.uuid4()),
        "iss": "estatemanager.co.ke",
        "aud": "estatemanager-api",
    }
    if estate_id is not None:
        to_encode["estate_id"] = estate_id

    return _encode_jwt(to_encode)


def create_password_reset_token(
    subject: str,
    expires_delta: timedelta | None = None,
    estate_id: int | None = None,
) -> str:
    """Create a short-lived, single-use password-reset token."""
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(hours=1)

    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "password_reset",
        "jti": str(uuid.uuid4()),
        "iss": "estatemanager.co.ke",
        "aud": "estatemanager-api",
    }
    if estate_id is not None:
        to_encode["estate_id"] = estate_id

    return _encode_jwt(to_encode)


def assert_token_type(payload: dict, expected_type: str) -> None:
    """Reject a token whose ``type`` claim does not match *expected_type*.

    This prevents e.g. a password-reset token from being used to authenticate
    to access-only APIs, or an access token being accepted where a refresh
    token is required.

    Raises HTTPException(401) on mismatch.
    """
    token_type = payload.get("type")
    if token_type != expected_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token type: expected {expected_type}",
        )


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token using Public Key for RS256."""
    try:
        verifying_key = settings.JWT_PUBLIC_KEY
        if not verifying_key:
            raise RuntimeError("JWT_PUBLIC_KEY must be set for RS256 verification")

        payload = jwt.decode(
            token,
            verifying_key,
            algorithms=[settings.JWT_ALGORITHM],
            audience="estatemanager-api",
            issuer="estatemanager.co.ke",
        )
        return dict(payload)
    except PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        ) from exc


# =========================================================================
# Security Headers Middleware
# =========================================================================


class SecurityHeadersMiddleware:
    """Pure-ASGI middleware that attaches security headers to every response.

    Implemented as pure ASGI (not ``@app.middleware`` / ``BaseHTTPMiddleware``) so
    escaped exceptions propagate cleanly to Starlette's ``ServerErrorMiddleware``
    for the generic 500 handler.
    """

    _HEADERS: ClassVar[dict[str, str]] = {
        "x-content-type-options": "nosniff",
        "x-frame-options": "DENY",
        "x-xss-protection": "1; mode=block",
        "strict-transport-security": "max-age=31536000; includeSubDomains; preload",
        "referrer-policy": "strict-origin-when-cross-origin",
        "permissions-policy": "camera=(), microphone=(), geolocation=(), interest-cohort=()",
        "content-security-policy": "; ".join(
            [
                "default-src 'self'",
                "script-src 'self'",
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
                "img-src 'self' data: https://*",
                "font-src 'self' https://fonts.gstatic.com",
                "connect-src 'self' https://api.openai.com",
                "frame-ancestors 'none'",
                "base-uri 'self'",
                "form-action 'self'",
            ]
        ),
        "cross-origin-opener-policy": "same-origin",
        "cross-origin-embedder-policy": "require-corp",
        "cross-origin-resource-policy": "same-origin",
    }

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers") or [])
                for name, value in self._HEADERS.items():
                    raw_name = name.encode("latin-1")
                    if not any(h[0] == raw_name for h in headers):
                        headers.append((raw_name, value.encode("latin-1")))
                message = dict(message, headers=headers)
            await send(message)

        await self.app(scope, receive, send_with_headers)


def setup_security(app):
    """
    Setup security headers middleware for the application.

    Uses a pure-ASGI middleware so that unhandled exceptions propagate cleanly
    to the generic 500 handler without the BaseHTTPMiddleware re-raise conflict.
    """
    app.add_middleware(SecurityHeadersMiddleware)


async def get_current_user(*args, **kwargs):
    """Compatibility wrapper for route modules that import get_current_user from security."""
    from app.core.deps import get_current_user as _get_current_user

    return await _get_current_user(*args, **kwargs)


CSRF_EXEMPT_PATHS = frozenset(
    {
        f"{settings.API_V1_STR}/auth/login",
        f"{settings.API_V1_STR}/auth/register",
        f"{settings.API_V1_STR}/auth/forgot-password",
        f"{settings.API_V1_STR}/auth/reset-password",
        f"{settings.API_V1_STR}/auth/mfa/login",
        f"{settings.API_V1_STR}/auth/mfa/recover",
        f"{settings.API_V1_STR}/auth/webauthn/login/options",
        f"{settings.API_V1_STR}/auth/webauthn/login/verify",
        f"{settings.API_V1_STR}/payments/mpesa/callback",
    }
)


def parse_cookie_header(cookie_header: str | None) -> dict[str, str]:
    """Parse a raw Cookie HTTP header into a key->value dict."""
    if not cookie_header:
        return {}
    cookie = SimpleCookie()
    try:
        cookie.load(cookie_header)
    except Exception:
        return {}
    return {k: v.value for k, v in cookie.items()}


def is_csrf_valid(
    *,
    method: str,
    path: str,
    authorization_header: str | None,
    cookies: dict[str, str],
    csrf_header: str | None,
) -> bool:
    """Validate double-submit CSRF token for cookie-authenticated mutations.

    Requests carrying an explicit ``Authorization: Bearer ...`` header are not
    vulnerable to ambient cookie CSRF. Public login/callback routes are exempt.
    """
    if method.upper() not in ("POST", "PUT", "PATCH", "DELETE"):
        return True
    if path.rstrip("/") in CSRF_EXEMPT_PATHS:
        return True
    if authorization_header:
        scheme, param = get_authorization_scheme_param(authorization_header)
        if scheme.lower() == "bearer" and param:
            return True
    has_auth_cookie = bool(cookies.get("access_token") or cookies.get("refresh_token"))
    if not has_auth_cookie:
        return True
    csrf_cookie = cookies.get("csrf_token")
    if not csrf_cookie or not csrf_header:
        return False
    return hmac.compare_digest(csrf_cookie, csrf_header)


async def verify_csrf(
    request: Request,
    x_csrf_token: str | None = Header(None, alias="X-CSRF-Token"),
) -> None:
    """Enforce double-submit CSRF protection for cookie-authenticated mutations."""
    if not is_csrf_valid(
        method=request.method,
        path=request.url.path,
        authorization_header=request.headers.get("Authorization"),
        cookies=dict(request.cookies),
        csrf_header=x_csrf_token,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token missing or invalid",
        )


async def verify_permission(user, permission: str, db) -> None:
    """DB-backed permission verifier replacing the stale-JWT-claim helper.

    This replaces the original implementation that accessed non-existent
    ``user.permissions`` and ``user.is_superuser`` attributes.  Permission
    resolution now goes through the UserService so that revocations take
    effect immediately without waiting for JWT expiry.
    """
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required"
        )

    if permission == "admin":
        from app.services.user import UserService

        user_service = UserService(db)
        user_perms = await user_service.get_user_permissions(user.id)
        if "admin" not in user_perms and "superadmin" not in user_perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
            )
        return

    from app.services.user import UserService

    user_service = UserService(db)
    user_perms = await user_service.get_user_permissions(user.id)
    if "*:all" in user_perms or "*" in user_perms:
        return
    if permission not in user_perms:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
