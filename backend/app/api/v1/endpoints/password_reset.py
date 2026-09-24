"""Password reset endpoints."""

from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_password_hash, create_access_token, create_password_reset_token, decode_token, assert_token_type
from app.db.session import get_db
from app.models.user import User
from app.services.email import EmailService

router = APIRouter()


class PasswordResetRequest(BaseModel):
    """Request password reset by email."""
    email: EmailStr


class PasswordReset(BaseModel):
    """Reset password with token."""
    token: str
    new_password: str = Field(..., min_length=8)


class PasswordChange(BaseModel):
    """Change password for authenticated user."""
    current_password: str
    new_password: str = Field(..., min_length=8)


@router.post("/forgot-password")
async def request_password_reset(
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
async def reset_password(
    data: PasswordReset,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Reset password using a dedicated password-reset token.

    The token MUST carry ``type == password_reset``.  Generic access tokens
    are rejected.  The token is single-use: its JTI is blacklisted after a
    successful reset so it cannot be replayed.
    """
    from app.core.security import decode_token
    from app.services.token_blacklist import blacklist_service
    import time

    # 1. Decode and verify token type
    try:
        payload = decode_token(data.token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired reset token",
        )

    assert_token_type(payload, "password_reset")

    jti = payload.get("jti")
    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid reset token: no subject",
        )

    # 2. Single-use: reject if JTI already blacklisted
    if jti and await blacklist_service.is_jti_blacklisted(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Reset token already used",
        )

    # 3. Load user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    # 4. Update password
    user.password_hash = get_password_hash(data.new_password)
    db.add(user)

    # 5. Blacklist the reset token JTI (single-use enforcement)
    if jti:
        exp = payload.get("exp", 0)
        expires_in = max(0, int(exp - time.time()))
        await blacklist_service.blacklist_jti(jti, expires_in)

    await db.commit()

    return {
        "success": True,
        "message": "Password reset successfully",
    }
