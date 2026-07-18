"""Schemas module - exports all Pydantic schemas."""

from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    TokenPayload,
)
from app.schemas.member import (
    MemberBase,
    MemberCreate,
    MemberUpdate,
    MemberResponse,
    MemberDetailResponse,
)
from app.schemas.property import (
    PlotBase,
    PlotCreate,
    PlotUpdate,
    PlotResponse,
    PlotDetailResponse,
)
from app.schemas.finance import (
    ContributionPlanBase,
    ContributionPlanCreate,
    ContributionPlanUpdate,
    ContributionBase,
    ContributionCreate,
    ContributionUpdate,
    ContributionResponse,
    PaymentBase,
    PaymentCreate,
    PaymentResponse,
)

__all__ = [
    # Auth schemas
    "LoginRequest",
    "LoginResponse",
    "RegisterRequest",
    "RegisterResponse",
    "RefreshTokenRequest",
    "RefreshTokenResponse",
    "TokenPayload",
    # Member schemas
    "MemberBase",
    "MemberCreate",
    "MemberUpdate",
    "MemberResponse",
    "MemberDetailResponse",
    # Property schemas
    "PlotBase",
    "PlotCreate",
    "PlotUpdate",
    "PlotResponse",
    "PlotDetailResponse",
    # Finance schemas
    "ContributionPlanBase",
    "ContributionPlanCreate",
    "ContributionPlanUpdate",
    "ContributionBase",
    "ContributionCreate",
    "ContributionUpdate",
    "ContributionResponse",
    "PaymentBase",
    "PaymentCreate",
    "PaymentResponse",
]