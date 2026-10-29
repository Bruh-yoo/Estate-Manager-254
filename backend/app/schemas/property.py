"""
Property schemas.

This module defines Pydantic models for property/plot requests and responses.
Pydantic provides automatic validation and serialization for API data.

The schemas follow the standardized response envelope format.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PlotBase(BaseModel):
    """
    Base plot schema.

    Contains the common fields shared by PlotCreate and PlotUpdate.

    Attributes:
        plot_number: Unique estate-issued plot number
        block: Block or area identifier
        size_sq_m: Size in square meters
        size_sq_f: Size in square feet
        category: Property category (residential, commercial)
        type: Property type (detached, semi-detached, apartment)
        status: Property status
        coordinates: GPS coordinates
        amenities: List of amenities
    """

    plot_number: str = Field(..., max_length=50)
    block: Optional[str] = Field(None, max_length=50)
    size_sq_m: Optional[float] = None
    size_sq_f: Optional[float] = None
    category: str = Field(..., max_length=50)  # residential, commercial
    type: Optional[str] = Field(None, max_length=50)  # detached, semi-detached, apartment
    status: Optional[str] = Field(default="available", max_length=50)
    zone_id: Optional[int] = None
    coordinates: Optional[dict] = None
    amenities: Optional[list] = None


class PlotCreate(PlotBase):
    """
    Plot creation schema.

    Used when creating a new property record.
    All fields are inherited from PlotBase.
    """


class PlotUpdate(BaseModel):
    """
    Plot update schema.

    Used when updating an existing property record.
    All fields are optional for partial updates.
    """

    plot_number: Optional[str] = Field(None, max_length=50)
    block: Optional[str] = Field(None, max_length=50)
    size_sq_m: Optional[float] = None
    size_sq_f: Optional[float] = None
    category: Optional[str] = Field(None, max_length=50)
    type: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = Field(None, max_length=50)
    zone_id: Optional[int] = None
    coordinates: Optional[dict] = None
    amenities: Optional[list] = None


class PlotResponse(BaseModel):
    """
    Plot response schema.

    Used for returning property data in API responses.
    Contains the essential fields for property identification.

    Attributes:
        id: Integer ID of the plot
        plot_number: Unique estate-issued plot number
        block: Block or area identifier
        size_sq_m: Size in square meters
        size_sq_f: Size in square feet
        category: Property category
        type: Property type
        status: Property status
    """

    id: int
    plot_number: str
    block: Optional[str] = None
    size_sq_m: Optional[float] = None
    size_sq_f: Optional[float] = None
    category: str
    type: Optional[str] = None
    status: str
    zone_id: Optional[int] = None
    occupancy_type: Optional[str] = None
    zone_code: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class PlotDetailResponse(PlotResponse):
    """
    Detailed plot response schema.

    Used for returning full property data in API responses.
    Inherits from PlotResponse and adds additional fields.

    Attributes:
        All fields from PlotResponse, plus:
        coordinates: GPS coordinates
        amenities: List of amenities
    """

    coordinates: Optional[dict] = None
    amenities: Optional[list] = None
