"""Property schemas."""

from typing import Optional

from pydantic import BaseModel, Field


class PlotBase(BaseModel):
    """Base plot schema."""

    plot_number: str = Field(..., max_length=50)
    block: Optional[str] = Field(None, max_length=50)
    size_sq_m: Optional[float] = None
    size_sq_f: Optional[float] = None
    category: str = Field(..., max_length=50)  # residential, commercial
    type: Optional[str] = Field(None, max_length=50)  # detached, semi-detached, apartment
    status: Optional[str] = Field(default="available", max_length=50)
    coordinates: Optional[dict] = None
    amenities: Optional[list] = None


class PlotCreate(PlotBase):
    """Plot creation schema."""

    pass


class PlotUpdate(BaseModel):
    """Plot update schema."""

    plot_number: Optional[str] = Field(None, max_length=50)
    block: Optional[str] = Field(None, max_length=50)
    size_sq_m: Optional[float] = None
    size_sq_f: Optional[float] = None
    category: Optional[str] = Field(None, max_length=50)
    type: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = Field(None, max_length=50)
    coordinates: Optional[dict] = None
    amenities: Optional[list] = None


class PlotResponse(BaseModel):
    """Plot response schema."""

    id: int
    plot_number: str
    block: Optional[str] = None
    size_sq_m: Optional[float] = None
    size_sq_f: Optional[float] = None
    category: str
    type: Optional[str] = None
    status: str

    class Config:
        from_attributes = True


class PlotDetailResponse(PlotResponse):
    """Detailed plot response schema."""

    coordinates: Optional[dict] = None
    amenities: Optional[list] = None