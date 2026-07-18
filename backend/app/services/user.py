"""User service for business logic."""

from typing import Optional, List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, Role
from app.schemas.auth import RegisterRequest
from app.core.security import get_password_hash


class UserService:
    """Service for user operations."""

    def __init__(self, db: AsyncSession):
        """Initialize service with database session."""
        self.db = db

    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        """Get user by ID."""
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_phone(self, phone: str) -> Optional[User]:
        """Get user by phone number."""
        result = await self.db.execute(select(User).where(User.phone == phone))
        return result.scalar_one_or_none()

    async def get_user_permissions(self, user_id: UUID) -> List[str]:
        """Get all permissions for a user based on their roles."""
        result = await self.db.execute(
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.roles).selectinload(UserRole.role))
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return []
        
        permissions = []
        for user_role in user.roles:
            if user_role.role and user_role.role.permissions:
                permissions.extend(user_role.role.permissions.keys())
        
        return list(set(permissions))

    async def create(self, user_data: RegisterRequest) -> User:
        """Create a new user."""
        user = User(
            email=user_data.email,
            phone=user_data.phone,
            password_hash=get_password_hash(user_data.password),
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            is_active=True,
            is_verified=False,
        )
        
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        
        return user

    async def update(self, user_id: UUID, user_data: dict) -> Optional[User]:
        """Update user data."""
        user = await self.get_by_id(user_id)
        
        if not user:
            return None
        
        for field, value in user_data.items():
            if hasattr(user, field) and field != "id":
                setattr(user, field, value)
        
        await self.db.commit()
        await self.db.refresh(user)
        
        return user

    async def assign_role(self, user_id: UUID, role_id: int) -> bool:
        """Assign a role to a user."""
        from app.models.user import UserRole
        
        user = await self.get_by_id(user_id)
        if not user:
            return False
        
        result = await self.db.execute(select(Role).where(Role.id == role_id))
        role = result.scalar_one_or_none()
        if not role:
            return False
        
        user_role = UserRole(user_id=user_id, role_id=role_id)
        self.db.add(user_role)
        await self.db.commit()
        
        return True

    async def remove_role(self, user_id: UUID, role_id: int) -> bool:
        """Remove a role from a user."""
        from app.models.user import UserRole
        
        result = await self.db.execute(
            select(UserRole).where(
                UserRole.user_id == user_id,
                UserRole.role_id == role_id
            )
        )
        user_role = result.scalar_one_or_none()
        
        if not user_role:
            return False
        
        await self.db.delete(user_role)
        await self.db.commit()
        
        return True


# Import after class definition to avoid circular imports
from sqlalchemy.orm import selectinload
from app.models.user import UserRole