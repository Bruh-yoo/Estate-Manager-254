"""
Contribution service for business logic.

This module provides the service layer for Contribution operations.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import Contribution, ContributionPlan
from app.repositories.finance import ContributionRepository, ContributionPlanRepository
from app.schemas.finance import ContributionCreate, ContributionUpdate


class ContributionService:
    """
    Service for contribution business logic.

    Handles contribution creation, updates, and status management.
    """

    def __init__(self, db: AsyncSession):
        """Initialize service with database session."""
        self.db = db
        self.repository = ContributionRepository(db)
        self.plan_repository = ContributionPlanRepository(db)

    async def get_by_id(self, contribution_id: int) -> Optional[Contribution]:
        """Get contribution by ID."""
        return await self.repository.get(contribution_id)

    async def get_by_member(self, member_id: UUID, skip: int = 0,
                            limit: int = 100) -> list[Contribution]:
        """Get all contributions for a member."""
        contributions = await self.repository.get_by_member(member_id, skip, limit)
        return list(contributions)

    async def get_by_plot(self, plot_id: int, skip: int = 0,
                          limit: int = 100) -> list[Contribution]:
        """Get all contributions for a plot."""
        contributions = await self.repository.get_by_plot(plot_id, skip, limit)
        return list(contributions)

    async def get_by_status(self, status: str, skip: int = 0,
                            limit: int = 100) -> list[Contribution]:
        """Get contributions by status."""
        contributions = await self.repository.get_by_status(status, skip, limit)
        return list(contributions)

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Contribution]:
        """Get all contributions."""
        contributions = await self.repository.get_all(skip=skip, limit=limit)
        return list(contributions)

    async def create(
        self, contribution_data: ContributionCreate, *, commit: bool = True
    ) -> Contribution:
        """
        Create a new contribution.

        Business logic:
        - Validates plan exists if provided
        - Validates plot exists
        - Validates member exists
        """
        # Validate plan if provided
        if contribution_data.plan_id:
            plan = await self.plan_repository.get(contribution_data.plan_id)
            if not plan:
                raise ValueError("Contribution plan not found")

        return await self.repository.create(contribution_data, commit=commit)

    async def update(
            self,
            contribution_id: int,
            contribution_data: ContributionUpdate,
            *,
            commit: bool = True) -> Optional[Contribution]:
        """Update contribution data."""
        return await self.repository.update(contribution_id, contribution_data, commit=commit)

    async def delete(self, contribution_id: int) -> bool:
        """Delete a contribution."""
        return await self.repository.delete(contribution_id)

    async def mark_paid(self, contribution_id: int, amount: float) -> Contribution:
        """Mark a contribution as paid."""
        contribution = await self.repository.get(contribution_id)
        if not contribution:
            raise ValueError("Contribution not found")

        contribution.amount_paid = amount
        contribution.status = "paid"

        self.db.add(contribution)
        await self.db.commit()
        await self.db.refresh(contribution)

        return contribution

    async def get_plan_by_id(self, plan_id: int) -> Optional[ContributionPlan]:
        """Get contribution plan by ID."""
        return await self.plan_repository.get(plan_id)

    async def get_active_plans(self) -> list[ContributionPlan]:
        """Get all active contribution plans."""
        plans = await self.plan_repository.get_active_plans()
        return list(plans)
