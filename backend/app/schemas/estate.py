"""Estate (tenant) API schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class EstateBrandingResponse(BaseModel):
    logo_url: Optional[str] = None
    logo_compact_url: Optional[str] = None
    display_name: Optional[str] = None
    tagline: Optional[str] = None
    colors: dict[str, str] = Field(default_factory=dict)


class EstateSettingsResponse(BaseModel):
    finance: dict[str, Any] = Field(default_factory=dict)
    roles: dict[str, Any] = Field(default_factory=dict)


class EstateProfileResponse(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str] = None
    is_active: bool
    branding: EstateBrandingResponse
    settings: EstateSettingsResponse
