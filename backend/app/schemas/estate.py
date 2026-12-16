"""Estate (tenant) API schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class EstateBrandingResponse(BaseModel):
    logo_url: str | None = None
    logo_compact_url: str | None = None
    display_name: str | None = None
    tagline: str | None = None
    colors: dict[str, str] = Field(default_factory=dict)


class EstateSettingsResponse(BaseModel):
    finance: dict[str, Any] = Field(default_factory=dict)
    roles: dict[str, Any] = Field(default_factory=dict)


class EstateProfileResponse(BaseModel):
    id: int
    code: str
    name: str
    description: str | None = None
    is_active: bool
    branding: EstateBrandingResponse
    settings: EstateSettingsResponse
