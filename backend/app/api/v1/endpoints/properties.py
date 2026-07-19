"""
Property endpoints.

This module provides the Property API endpoints:
- GET /properties - List all plots (with pagination)
- GET /properties/{id} - Get plot by ID
- POST /properties - Create a new plot
- PUT /properties/{id} - Update plot data
- DELETE /properties/{id} - Delete a plot

All endpoints require authentication via JWT token.
"""

from typing import Any, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import oauth2_scheme
from app.db.session import get_db
from app.models.property import Plot, PlotOwner
from app.schemas.property import (
    PlotCreate,
    PlotUpdate,
    PlotResponse,
    PlotDetailResponse,
)

# Create router for property endpoints
router = APIRouter()


@router.get("/", response_model=List[PlotResponse])
async def get_plots(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Get all plots.
    
    Returns a paginated list of all properties in the estate.
    
    Args:
        skip: Number of records to skip (for pagination)
        limit: Maximum number of records to return
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        List of PlotResponse objects
    """
    result = await db.execute(select(Plot).offset(skip).limit(limit))
    plots = result.scalars().all()
    return [PlotResponse.model_validate(p) for p in plots]


@router.get("/{plot_id}", response_model=PlotDetailResponse)
async def get_plot(
    plot_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Get plot by ID.
    
    Returns detailed information about a specific property.
    
    Args:
        plot_id: Integer ID of the plot to retrieve
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        PlotDetailResponse with plot details
        
    Raises:
        HTTPException: 404 if plot not found
    """
    result = await db.execute(select(Plot).where(Plot.id == plot_id))
    plot = result.scalar_one_or_none()

    if not plot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    return PlotDetailResponse.model_validate(plot)


@router.post("/", response_model=PlotResponse, status_code=status.HTTP_201_CREATED)
async def create_plot(
    plot_data: PlotCreate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Create a new plot.
    
    Creates a new property record in the system.
    
    Args:
        plot_data: Plot creation data
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        PlotResponse with created plot
    """
    plot = Plot(
        plot_number=plot_data.plot_number,
        block=plot_data.block,
        size_sq_m=plot_data.size_sq_m,
        size_sq_f=plot_data.size_sq_f,
        category=plot_data.category,
        type=plot_data.type,
        status=plot_data.status,
        coordinates=plot_data.coordinates,
        amenities=plot_data.amenities,
    )

    db.add(plot)
    await db.commit()
    await db.refresh(plot)

    return PlotResponse.model_validate(plot)


@router.put("/{plot_id}", response_model=PlotResponse)
async def update_plot(
    plot_id: int,
    plot_data: PlotUpdate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Update plot data.
    
    Updates only the fields provided in the request.
    
    Args:
        plot_id: Integer ID of the plot to update
        plot_data: Plot update data
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        PlotResponse with updated plot
        
    Raises:
        HTTPException: 404 if plot not found
    """
    result = await db.execute(select(Plot).where(Plot.id == plot_id))
    plot = result.scalar_one_or_none()

    if not plot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    # Update fields that were set in the request
    for field, value in plot_data.model_dump(exclude_unset=True).items():
        if hasattr(plot, field):
            setattr(plot, field, value)

    await db.commit()
    await db.refresh(plot)

    return PlotResponse.model_validate(plot)


@router.delete("/{plot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_plot(
    plot_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> None:
    """
    Delete a plot.
    
    Removes the property record from the system.
    
    Args:
        plot_id: Integer ID of the plot to delete
        db: Database session
        token: JWT token (validated but not used)
        
    Raises:
        HTTPException: 404 if plot not found
    """
    result = await db.execute(select(Plot).where(Plot.id == plot_id))
    plot = result.scalar_one_or_none()

    if not plot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    await db.delete(plot)
    await db.commit()