"""
Property repository for data access.

This module provides the repository for Plot model operations.
"""

from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.property import Plot, PlotOwner
from app.repositories.base import SQLAlchemyRepository
from app.schemas.property import PlotCreate, PlotUpdate


class PlotRepository(SQLAlchemyRepository[Plot, PlotCreate, PlotUpdate]):
    """
    Repository for Plot model with additional query methods.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize plot repository."""
        super().__init__(db, Plot)
    
    async def get_by_plot_number(self, plot_number: str) -> Optional[Plot]:
        """Get plot by plot number."""
        result = await self.db.execute(select(Plot).where(Plot.plot_number == plot_number))
        return result.scalar_one_or_none()
    
    async def get_by_block(self, block: str, skip: int = 0, limit: int = 100):
        """Get all plots in a block."""
        result = await self.db.execute(
            select(Plot)
            .where(Plot.block == block)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()


class PlotOwnerRepository(SQLAlchemyRepository[PlotOwner, Any, Any]):
    """
    Repository for PlotOwner model.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize plot owner repository."""
        super().__init__(db, PlotOwner)
    
    async def get_by_plot(self, plot_id: int) -> list[PlotOwner]:
        """Get all owners for a plot."""
        result = await self.db.execute(select(PlotOwner).where(PlotOwner.plot_id == plot_id))
        return result.scalars().all()
    
    async def get_by_member(self, member_id: UUID) -> list[PlotOwner]:
        """Get all plots owned by a member."""
        result = await self.db.execute(select(PlotOwner).where(PlotOwner.member_id == member_id))
        return result.scalars().all()