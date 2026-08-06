"""
Authentication schemas.

This module defines Pydantic models for authentication requests and responses.
Pydantic provides automatic validation and serialization for API data.

All schemas follow the standardized response envelope format:
{
    "success": bool,
    "data": dict,
    "message": str
}
"""

from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    """
    Login request schema.

    Contains the credentials needed for authentication.
    The password must be at least 8 characters.

    Attributes:
        email: User's email address
        password: User's password (min 8 characters)
    """

    email: EmailStr
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password - minimum 8 characters",
    )

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Ensure password has minimum complexity."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class LoginResponse(BaseModel):
    """
    Login response schema.

    Returns the authentication tokens and metadata.

    Attributes:
        success: Always True for successful login attempt
        data: Contains access_token, refresh_token, token_type, expires_in OR mfa_required, mfa_token
        message: Success message
    """

    success: bool
    data: dict
    message: str


class MFASetupResponse(BaseModel):
    """Schema for MFA setup response."""
    success: bool
    data: dict  # contains secret, qr_code_base64, backup_codes
    message: str


class MFAVerifyRequest(BaseModel):
    """Schema for verifying MFA setup."""
    code: str = Field(..., min_length=6, max_length=6)
    secret: str  # The temporary secret from setup


class MFALoginRequest(BaseModel):
    """Schema for second-factor login."""
    mfa_token: str
    code: str = Field(..., min_length=6, max_length=12)  # Allow for backup codes (8 chars)


class MFARecoveryRequest(BaseModel):
    """Schema for account recovery using backup code."""
    mfa_token: str
    backup_code: str = Field(..., min_length=8, max_length=12)


class WebAuthnRegisterVerifyRequest(BaseModel):
    """Schema for WebAuthn registration verification."""
    response: dict
    challenge: str


class WebAuthnLoginVerifyRequest(BaseModel):
    """Schema for WebAuthn login verification."""
    mfa_token: str
    response: dict
    challenge: str


class RegisterRequest(BaseModel):
    """
    Registration request schema.

    Contains the data needed to create a new user account.

    Attributes:
        email: User's email address (must be valid email format)
        phone: Optional phone number
        password: User's password (min 8 characters)
        first_name: User's first name
        last_name: User's last name
    """

    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
    )
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Ensure password has minimum complexity."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class RegisterResponse(BaseModel):
    """
    Registration response schema.

    Returns the created user's basic information.

    Attributes:
        success: Always True for successful registration
        data: Contains user_id and email
        message: Success message
    """

    success: bool
    data: dict
    message: str


class RefreshTokenRequest(BaseModel):
    """
    Refresh token request schema.

    Contains the refresh token to exchange for a new access token.

    Attributes:
        refresh_token: The refresh token from a previous login
    """

    refresh_token: str = Field(..., min_length=10)


class RefreshTokenResponse(BaseModel):
    """
    Refresh token response schema.

    Returns a new access token.

    Attributes:
        success: Always True for successful refresh
        data: Contains access_token, token_type, expires_in
        message: Success message
    """

    success: bool
    data: dict
    message: str


class TokenPayload(BaseModel):
    """
    Token payload schema.

    Represents the decoded JWT token payload.
    Used for type-safe access to token claims.

    Attributes:
        sub: Subject (user ID)
        exp: Expiration timestamp
        permissions: List of user permissions
        type: Token type ("access" or "refresh")
    """

    sub: str
    exp: int
    permissions: list[str] = []
    type: str
