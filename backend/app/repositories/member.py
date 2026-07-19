"""
Member repository for data access.

This module provides the repository for Member model operations.
"""

from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.models.finance import Payment, Contribution
from app.repositories.base import SQLAlchemyRepository
from app.schemas.member import MemberCreate, MemberUpdate


class MemberRepository(SQLAlchemyRepository[Member, MemberCreate, MemberUpdate]):
    """
    Repository for Member model with additional query methods.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize member repository."""
        super().__init__(db, Member)
    
    async def get_by_user_id(self, user_id: UUID) -> Optional[Member]:
        """Get member by user ID."""
        result = await self.db.execute(select(Member).where(Member.id == user_id))
        return result.scalar_one_or_none()
    
    async def get_by_member_number(self, member_number: str) -> Optional[Member]:
        """Get member by member number."""
        result = await self.db.execute(
            select(Member).where(Member.member_number == member_number)
        )
        return result.scalar_one_or_none()
    
    async def calculate_balance(self, member_id: UUID) -> float:
        """
        Calculate member's outstanding balance.
        
        Sum of all unpaid contributions minus payments made.
        """
        # Get all contributions for member
        contrib_result = await self.db.execute(
            select(Contribution).where(Contribution.member_id == member_id)
        )
        contributions = contrib_result.scalars().all()
        
        # Get all payments for member
        payment_result = await self.db.execute(
            select(Payment).where(Payment.member_id == member_id)
        )
        payments = payment_result.scalars().all()
        
        total_due = sum(c.amount_due for c in contributions)
        total_paid = sum(p.amount for p in payments)
        
        return float(total_due - total_paid)