"""
Property schemas.

This module defines Pydantic models for property/plot requests and responses.
Pydantic provides automatic validation and serialization for API data.

The schemas follow the standardized response envelope format.
"""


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
    block: str | None = Field(None, max_length=50)
    size_sq_m: float | None = None
    size_sq_f: float | None = None
    category: str = Field(..., max_length=50)  # residential, commercial
    type: str | None = Field(None, max_length=50)  # detached, semi-detached, apartment
    status: str | None = Field(default="available", max_length=50)
    zone_id: int | None = None
    coordinates: dict | None = None
    amenities: list | None = None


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

    plot_number: str | None = Field(None, max_length=50)
    block: str | None = Field(None, max_length=50)
    size_sq_m: float | None = None
    size_sq_f: float | None = None
    category: str | None = Field(None, max_length=50)
    type: str | None = Field(None, max_length=50)
    status: str | None = Field(None, max_length=50)
    zone_id: int | None = None
    coordinates: dict | None = None
    amenities: list | None = None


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
    block: str | None = None
    size_sq_m: float | None = None
    size_sq_f: float | None = None
    category: str
    type: str | None = None
    status: str
    zone_id: int | None = None
    occupancy_type: str | None = None
    zone_code: str | None = None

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

    coordinates: dict | None = None
    amenities: list | None = None
