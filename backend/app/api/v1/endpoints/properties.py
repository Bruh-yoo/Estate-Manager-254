"""Property endpoints."""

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

router = APIRouter()


@router.get("/", response_model=List[PlotResponse])
async def get_plots(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Get all plots."""
    result = await db.execute(select(Plot).offset(skip).limit(limit))
    plots = result.scalars().all()
    return [PlotResponse.from_orm(p) for p in plots]


@router.get("/{plot_id}", response_model=PlotDetailResponse)
async def get_plot(
    plot_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Get plot by ID."""
    result = await db.execute(select(Plot).where(Plot.id == plot_id))
    plot = result.scalar_one_or_none()

    if not plot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    return PlotDetailResponse.from_orm(plot)


@router.post("/", response_model=PlotResponse, status_code=status.HTTP_201_CREATED)
async def create_plot(
    plot_data: PlotCreate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Create a new plot."""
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

    return PlotResponse.from_orm(plot)


@router.put("/{plot_id}", response_model=PlotResponse)
async def update_plot(
    plot_id: int,
    plot_data: PlotUpdate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Update plot data."""
    result = await db.execute(select(Plot).where(Plot.id == plot_id))
    plot = result.scalar_one_or_none()

    if not plot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    # Update fields
    for field, value in plot_data.dict(exclude_unset=True).items():
        if hasattr(plot, field):
            setattr(plot, field, value)

    await db.commit()
    await db.refresh(plot)

    return PlotResponse.from_orm(plot)


@router.delete("/{plot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_plot(
    plot_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> None:
    """Delete a plot."""
    result = await db.execute(select(Plot).where(Plot.id == plot_id))
    plot = result.scalar_one_or_none()

    if not plot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    await db.delete(plot)
    await db.commit()