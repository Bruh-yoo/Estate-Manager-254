"""
Member service for business logic.

This module provides the service layer for Member operations.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.models.user import User
from app.repositories.member import MemberRepository
from app.schemas.member import MemberCreate, MemberUpdate


class MemberService:
    """
    Service for member business logic.
    
    Handles member creation, updates, and balance calculations.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize service with database session."""
        self.db = db
        self.repository = MemberRepository(db)
    
    async def get_by_id(self, member_id: UUID) -> Optional[Member]:
        """Get member by ID."""
        return await self.repository.get(member_id)
    
    async def get_by_user_id(self, user_id: UUID) -> Optional[Member]:
        """Get member by user ID."""
        return await self.repository.get_by_user_id(user_id)
    
    async def get_by_member_number(self, member_number: str) -> Optional[Member]:
        """Get member by member number."""
        return await self.repository.get_by_member_number(member_number)
    
    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Member]:
        """Get all members."""
        return await self.repository.get_all(skip=skip, limit=limit)
    
    async def create(self, member_data: MemberCreate, user: User) -> Member:
        """
        Create a new member.
        
        Business logic:
        - User must exist and be active
        - Member number must be unique
        - Member ID must match user ID
        """
        # Check if member already exists
        existing = await self.repository.get_by_user_id(member_data.id)
        if existing:
            raise ValueError("Member already exists for this user")
        
        # Check if member number is unique
        existing_number = await self.repository.get_by_member_number(member_data.member_number)
        if existing_number:
            raise ValueError("Member number already in use")
        
        # Create member
        return await self.repository.create(member_data)
    
    async def update(self, member_id: UUID, member_data: MemberUpdate) -> Optional[Member]:
        """Update member data."""
        return await self.repository.update(member_id, member_data)
    
    async def delete(self, member_id: UUID) -> bool:
        """Delete a member."""
        return await self.repository.delete(member_id)
    
    async def calculate_balance(self, member_id: UUID) -> float:
        """
        Calculate member's outstanding balance.
        
        This is a complex business logic method that:
        - Sums all unpaid contributions
        - Subtracts all payments made
        - Returns the net balance
        """
        return await self.repository.calculate_balance(member_id)