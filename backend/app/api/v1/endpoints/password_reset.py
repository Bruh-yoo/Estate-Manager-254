"""Password reset endpoints."""

from datetime import timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.default_passwords import clear_must_change_password
from app.core.limiter import limiter
from app.core.password_policy import validate_password_against_nist_policy
from app.core.security import (
    assert_token_type,
    create_password_reset_token,
    decode_token,
    get_password_hash,
)
from app.core.deps import bind_token_rls_context
from app.db.session import get_db
from app.models.user import User
from app.services.audit import AuditService
from app.services.email import EmailService

router = APIRouter()


class PasswordResetRequest(BaseModel):
    """Request password reset by email."""

    email: EmailStr


class PasswordReset(BaseModel):
    """Reset password with token."""

    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


class PasswordChange(BaseModel):
    """Change password for authenticated user."""

    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


@router.post("/forgot-password")
@limiter.limit("5/minute")
async def request_password_reset(
    request: Request,
    data: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Request password reset - sends email with token."""
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user:
        # Don't reveal if email exists (security best practice)
        return {
            "success": True,
            "message": "If email exists, reset link will be sent",
        }

    # Create password reset token (valid for 1 hour, dedicated type)
    reset_token = create_password_reset_token(
        subject=str(user.id),
        expires_delta=timedelta(hours=1),
        estate_id=user.estate_id,
    )

    # Send email with reset link
    email_service = EmailService()
    reset_link = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
    await email_service.send_password_reset(
        email=user.email,
        name=user.first_name,
        reset_link=reset_link,
    )

    return {
        "success": True,
        "message": "If email exists, reset link will be sent",
    }


@router.post("/reset-password")
@limiter.limit("5/minute")
async def reset_password(
    request: Request,
    data: PasswordReset,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Reset password using a dedicated password-reset token.

    The token MUST carry ``type == password_reset``.  Generic access tokens
    are rejected.  The token is single-use: its JTI is blacklisted after a
    successful reset so it cannot be replayed, and all prior user sessions
    are revoked.
    """
    import time

    from app.services.token_blacklist import blacklist_service

    # 1. Decode and verify token type
    try:
        payload = decode_token(data.token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired reset token",
        ) from None

    assert_token_type(payload, "password_reset")
    await bind_token_rls_context(db, payload)

    jti = payload.get("jti")
    user_id_raw = payload.get("sub")

    if not user_id_raw:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid reset token: no subject",
        )

    try:
        user_uuid = UUID(str(user_id_raw))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid reset token: malformed subject",
        ) from None

    # 2. Single-use: reject if JTI already blacklisted
    if jti and await blacklist_service.is_jti_blacklisted(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Reset token already used",
        )

    # 3. Load user under the signed token's tenant context.
    user_result = await db.execute(select(User).where(User.id == user_uuid))
    user = user_result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or disabled",
        )

    ok, reason = await validate_password_against_nist_policy(
        data.new_password,
        has_mfa=bool(getattr(user, "mfa_enabled", False)),
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=reason or "Password does not meet security policy",
        )

    # 4. Update password, clear temporary-password flags and lockout state
    user.password_hash = get_password_hash(data.new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    clear_must_change_password(user)
    db.add(user)

    # 5. Blacklist the reset token JTI (single-use) and revoke existing sessions
    if jti:
        exp = payload.get("exp", 0)
        expires_in = max(0, int(exp - time.time()))
        await blacklist_service.blacklist_jti(jti, expires_in)
    await blacklist_service.revoke_user_sessions(str(user.id))

    try:
        await AuditService.log_action(
            db=db,
            action="auth.password_reset",
            user_id=user.id,
            resource_type="user",
            resource_id=str(user.id),
            request=request,
            risk_score=0.4,
        )
    except Exception as exc:
        import structlog

        structlog.get_logger(__name__).error(
            "auth_audit_write_failed",
            action="auth.password_reset",
            error=type(exc).__name__,
        )

    await db.commit()

    return {
        "success": True,
        "message": "Password reset successfully",
    }
