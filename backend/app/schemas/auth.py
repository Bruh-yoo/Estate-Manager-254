"""Authentication schemas."""

from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Login request schema."""

    email: EmailStr
    password: str = Field(..., min_length=8)


class LoginResponse(BaseModel):
    """Login response schema."""

    success: bool
    data: dict
    message: str


class RegisterRequest(BaseModel):
    """Registration request schema."""

    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    password: str = Field(..., min_length=8)
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)


class RegisterResponse(BaseModel):
    """Registration response schema."""

    success: bool
    data: dict
    message: str


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema."""

    refresh_token: str


class RefreshTokenResponse(BaseModel):
    """Refresh token response schema."""

    success: bool
    data: dict
    message: str


class TokenPayload(BaseModel):
    """Token payload schema."""

    sub: str
    exp: int
    permissions: list[str] = []
    type: str