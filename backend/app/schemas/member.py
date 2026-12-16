"""
Member schemas.

This module defines Pydantic models for member requests and responses.
Pydantic provides automatic validation and serialization for API data.

The schemas follow the standardized response envelope format:
{
    "success": bool,
    "data": dict,
    "message": str
}
"""

from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MemberBase(BaseModel):
    """
    Base member schema.

    Contains the common fields shared by MemberCreate and MemberUpdate.
    This is used for documentation and as a base class.

    Attributes:
        member_number: Unique estate-issued member number
        id_number: National ID number
        kra_pin: Kenya Revenue Authority PIN
        address: Physical address
        emergency_contact: Emergency contact details
        family_members: Family member information
        vehicles: Vehicle information
        membership_start: When membership began
        status: Member status
    """

    member_number: str = Field(..., max_length=50)
    estate_id: int | None = None
    id_number: str | None = Field(None, max_length=50)
    kra_pin: str | None = Field(None, max_length=50)
    address: str | None = None
    emergency_contact: dict | None = None
    family_members: list | None = None
    vehicles: list | None = None
    membership_start: date | None = None
    status: str | None = Field(default="active", max_length=20)


class MemberCreate(MemberBase):
    """
    Member creation schema.

    Used when creating a new member profile.
    The id field is required and must match an existing user.

    Attributes:
        id: UUID of the associated user (required)
    """

    id: UUID


class MemberUpdate(BaseModel):
    """
    Member update schema.

    Used when updating an existing member profile.
    All fields are optional for partial updates.

    Attributes:
        All fields from MemberBase, but optional
    """

    member_number: str | None = Field(None, max_length=50)
    estate_id: int | None = None
    id_number: str | None = Field(None, max_length=50)
    kra_pin: str | None = Field(None, max_length=50)
    address: str | None = None
    emergency_contact: dict | None = None
    family_members: list | None = None
    vehicles: list | None = None
    membership_start: date | None = None
    membership_end: date | None = None
    status: str | None = Field(None, max_length=20)


class MemberResponse(BaseModel):
    """
    Member response schema.

    Used for returning member data in API responses.
    Contains the essential fields for member identification.

    Attributes:
        id: UUID of the member
        member_number: Unique estate-issued member number
        id_number: National ID number
        kra_pin: Kenya Revenue Authority PIN
        address: Physical address
        status: Member status
        first_name: From linked user account
        last_name: From linked user account
        email: From linked user account
        phone: From linked user account
    """

    id: UUID
    member_number: str
    estate_id: int | None = None
    id_number: str | None = None
    kra_pin: str | None = None
    address: str | None = None
    status: str
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None
    occupancy_type: str | None = None
    plot_zone: str | None = None

    model_config = ConfigDict(from_attributes=True)


class MemberDetailResponse(MemberResponse):
    """
    Detailed member response schema.

    Used for returning full member data in API responses.
    Inherits from MemberResponse and adds additional fields.

    Attributes:
        All fields from MemberResponse, plus:
        emergency_contact: Emergency contact details
        family_members: Family member information
        vehicles: Vehicle information
        membership_start: When membership began
        membership_end: When membership ended
    """

    emergency_contact: dict | None = None
    family_members: list | None = None
    vehicles: list | None = None
    membership_start: date | None = None
    membership_end: date | None = None
