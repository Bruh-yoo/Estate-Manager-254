"""
Property service for business logic.

This module provides the service layer for Property operations.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.property import Plot, PlotOwner
from app.repositories.property import PlotRepository, PlotOwnerRepository
from app.schemas.property import PlotCreate, PlotUpdate


class PropertyService:
    """
    Service for property/plot business logic.

    Handles plot creation, updates, and ownership management.
    """

    def __init__(self, db: AsyncSession):
        """Initialize service with database session."""
        self.db = db
        self.plot_repository = PlotRepository(db)
        self.owner_repository = PlotOwnerRepository(db)

    async def get_plot_by_id(self, plot_id: int) -> Optional[Plot]:
        """Get plot by ID."""
        return await self.plot_repository.get(plot_id)

    async def get_plot_by_number(
        self, plot_number: str, *, load_relationships: bool = True
    ) -> Optional[Plot]:
        """Get plot by plot number."""
        return await self.plot_repository.get_by_plot_number(
            plot_number, load_relationships=load_relationships
        )

    async def get_plots_by_block(self, block: str, skip: int = 0, limit: int = 100) -> list[Plot]:
        """Get all plots in a block."""
        plots = await self.plot_repository.get_by_block(block, skip, limit)
        return list(plots)

    async def get_all_plots(self, skip: int = 0, limit: int = 100) -> list[Plot]:
        """Get all plots."""
        plots = await self.plot_repository.get_all(skip=skip, limit=limit)
        return list(plots)

    async def create_plot(self, plot_data: PlotCreate, *, commit: bool = True) -> Plot:
        """
        Create a new plot.

        Business logic:
        - Plot number must be unique
        """
        # Check if plot number is unique
        existing = await self.plot_repository.get_by_plot_number(plot_data.plot_number)
        if existing:
            raise ValueError("Plot number already in use")

        return await self.plot_repository.create(plot_data, commit=commit)

    async def update_plot(
        self, plot_id: int, plot_data: PlotUpdate, *, commit: bool = True
    ) -> Optional[Plot]:
        """Update plot data."""
        return await self.plot_repository.update(plot_id, plot_data, commit=commit)

    async def delete_plot(self, plot_id: int) -> bool:
        """Delete a plot."""
        return await self.plot_repository.delete(plot_id)

    async def assign_owner(
        self,
        plot_id: int,
        member_id: UUID,
        ownership_type: str = "owner",
        share_percentage: float = 100.00,
    ) -> PlotOwner:
        """Assign a member as owner of a plot."""
        from app.models.property import PlotOwner

        # Check if plot exists
        plot = await self.plot_repository.get(plot_id)
        if not plot:
            raise ValueError("Plot not found")

        # Create ownership record
        owner = PlotOwner(
            plot_id=plot_id,
            member_id=member_id,
            ownership_type=ownership_type,
            share_percentage=share_percentage,
        )

        self.db.add(owner)
        await self.db.commit()
        await self.db.refresh(owner)

        return owner

    async def get_plot_owners(self, plot_id: int) -> list[PlotOwner]:
        """Get all owners of a plot."""
        owners = await self.owner_repository.get_by_plot(plot_id)
        return list(owners)

    async def get_member_plots(self, member_id: UUID) -> list[PlotOwner]:
        """Get all plots owned by a member."""
        owners = await self.owner_repository.get_by_member(member_id)
        return list(owners)

    async def is_owner(self, plot_id: int, user_id: UUID) -> bool:
        """Check if a user is an owner of a plot."""
        owners = await self.get_plot_owners(plot_id)
        # Note: member_id in PlotOwner matches User.id
        return any(o.member_id == user_id for o in owners)
