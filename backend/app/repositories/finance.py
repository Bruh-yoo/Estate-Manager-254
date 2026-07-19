"""
Finance repository for data access.

This module provides repositories for Payment and Contribution models.
"""

from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import Payment, Contribution, ContributionPlan
from app.repositories.base import SQLAlchemyRepository
from app.schemas.finance import PaymentCreate, PaymentUpdate, ContributionCreate, ContributionUpdate


class PaymentRepository(SQLAlchemyRepository[Payment, PaymentCreate, PaymentUpdate]):
    """
    Repository for Payment model with additional query methods.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize payment repository."""
        super().__init__(db, Payment)
    
    async def get_by_member(self, member_id: UUID, skip: int = 0, limit: int = 100):
        """Get all payments for a member."""
        result = await self.db.execute(
            select(Payment)
            .where(Payment.member_id == member_id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
    
    async def get_by_contribution(self, contribution_id: int) -> list[Payment]:
        """Get all payments for a contribution."""
        result = await self.db.execute(
            select(Payment).where(Payment.contribution_id == contribution_id)
        )
        return result.scalars().all()
    
    async def get_by_reference(self, reference: str) -> Optional[Payment]:
        """Get payment by reference number."""
        result = await self.db.execute(select(Payment).where(Payment.reference == reference))
        return result.scalar_one_or_none()


class ContributionRepository(SQLAlchemyRepository[Contribution, ContributionCreate, ContributionUpdate]):
    """
    Repository for Contribution model with additional query methods.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize contribution repository."""
        super().__init__(db, Contribution)
    
    async def get_by_member(self, member_id: UUID, skip: int = 0, limit: int = 100):
        """Get all contributions for a member."""
        result = await self.db.execute(
            select(Contribution)
            .where(Contribution.member_id == member_id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
    
    async def get_by_plot(self, plot_id: int, skip: int = 0, limit: int = 100):
        """Get all contributions for a plot."""
        result = await self.db.execute(
            select(Contribution)
            .where(Contribution.plot_id == plot_id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
    
    async def get_by_status(self, status: str, skip: int = 0, limit: int = 100):
        """Get contributions by status."""
        result = await self.db.execute(
            select(Contribution)
            .where(Contribution.status == status)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()


class ContributionPlanRepository(SQLAlchemyRepository[ContributionPlan, Any, Any]):
    """
    Repository for ContributionPlan model.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize contribution plan repository."""
        super().__init__(db, ContributionPlan)
    
    async def get_active_plans(self) -> list[ContributionPlan]:
        """Get all active contribution plans."""
        result = await self.db.execute(
            select(ContributionPlan).where(ContributionPlan.is_active == True)
        )
        return result.scalars().all()
    
    async def get_by_type(self, contribution_type: str) -> list[ContributionPlan]:
        """Get plans by contribution type."""
        result = await self.db.execute(
            select(ContributionPlan).where(ContributionPlan.contribution_type == contribution_type)
        )
        return result.scalars().all()