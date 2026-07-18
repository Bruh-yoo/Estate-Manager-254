"""Member schemas."""

from datetime import date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MemberBase(BaseModel):
    """Base member schema."""

    member_number: str = Field(..., max_length=50)
    id_number: Optional[str] = Field(None, max_length=50)
    kra_pin: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    emergency_contact: Optional[dict] = None
    family_members: Optional[list] = None
    vehicles: Optional[list] = None
    membership_start: Optional[date] = None
    status: Optional[str] = Field(default="active", max_length=20)


class MemberCreate(MemberBase):
    """Member creation schema."""

    id: UUID


class MemberUpdate(BaseModel):
    """Member update schema."""

    member_number: Optional[str] = Field(None, max_length=50)
    id_number: Optional[str] = Field(None, max_length=50)
    kra_pin: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    emergency_contact: Optional[dict] = None
    family_members: Optional[list] = None
    vehicles: Optional[list] = None
    membership_start: Optional[date] = None
    membership_end: Optional[date] = None
    status: Optional[str] = Field(None, max_length=20)


class MemberResponse(BaseModel):
    """Member response schema."""

    id: UUID
    member_number: str
    id_number: Optional[str] = None
    kra_pin: Optional[str] = None
    address: Optional[str] = None
    status: str

    class Config:
        from_attributes = True


class MemberDetailResponse(MemberResponse):
    """Detailed member response schema."""

    emergency_contact: Optional[dict] = None
    family_members: Optional[list] = None
    vehicles: Optional[list] = None
    membership_start: Optional[date] = None
    membership_end: Optional[date] = None