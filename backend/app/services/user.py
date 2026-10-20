"""
User service for business logic.

This module provides the service layer for User operations.
The service layer contains business logic and coordinates between
the API layer and the data access layer (repositories).

The UserService handles:
- User CRUD operations
- Permission management
- Role assignment and removal
- User authentication support
"""

from typing import Any, List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import get_password_hash
from app.models.user import Role, User, UserRole
from app.schemas.auth import RegisterRequest
from app.services.audit import AuditService

logger = structlog.get_logger()


class UserService:
    """
    Service for user business logic.

    This service provides methods for user management operations.
    It uses the database session directly for queries but could
    be refactored to use a repository pattern.

    The service layer is responsible for:
    - Validating business rules
    - Coordinating database operations
    - Returning domain objects to the API layer
    """

    def __init__(self, db: AsyncSession):
        """
        Initialize service with database session.

        Args:
            db: SQLAlchemy async session for database operations
        """
        self.db = db

    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: UUID of the user to retrieve

        Returns:
            User object if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.

        Email is used as the primary login identifier.

        Args:
            email: Email address to search for

        Returns:
            User object if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_phone(self, phone: str) -> Optional[User]:
        """
        Get user by phone number.

        Phone can be used as an alternative login identifier.

        Args:
            phone: Phone number to search for

        Returns:
            User object if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.phone == phone))
        return result.scalar_one_or_none()

    async def get_user_permissions(self, user_id: UUID) -> List[str]:
        """
        Get all permissions for a user based on their roles.

        This method:
        1. Loads the user with their roles
        2. Extracts permissions from each role
        3. Returns a unique list of all permissions

        Permissions are stored in the Role model as a JSON object
        and are used for RBAC authorization.

        Args:
            user_id: UUID of the user

        Returns:
            List of unique permission strings
        """
        try:
            result = await self.db.execute(
                select(User)
                .where(User.id == user_id)
                .options(selectinload(User.roles).selectinload(UserRole.role))
            )
            user = result.scalar_one_or_none()

            if not user:
                return []

            permissions: set[str] = set()
            for user_role in user.roles:
                if not user_role.role:
                    continue

                # Validate permissions is a dict
                if isinstance(user_role.role.permissions, dict):
                    for key, value in user_role.role.permissions.items():
                        # Key-as-permission: "members:read" (flattened colon format)
                        permissions.add(key)
                        # Legacy map: {"members": "manage"} -> also emit "members:manage"
                        if ":" not in key and value:
                            permissions.add(f"{key}:{value}")
                            # "all" implies read+write+manage for the resource
                            if value == "all":
                                for action in ("read", "write", "manage", "view", "access"):
                                    permissions.add(f"{key}:{action}")
                else:
                    logger.warning(
                        "invalid_role_permissions",
                        user_id=str(user_id),
                        role_id=user_role.role_id,
                    )

            return list(permissions)
        except Exception as e:
            logger.error("permission_fetch_error", user_id=str(user_id), error=str(e))
            return []

    async def create(self, user_data: RegisterRequest, request: Optional[Any] = None) -> User:
        """
        Create a new user.
        """
        from app.core.config import settings
        from app.services.estate import EstateService

        estate_id = None
        default_code = (settings.DEFAULT_ESTATE_CODE or "").strip()
        if default_code:
            estate = await EstateService(self.db).get_by_code(default_code.upper())
            if estate:
                estate_id = estate.id

        user = User(
            email=user_data.email,
            phone=user_data.phone,
            password_hash=get_password_hash(user_data.password),
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            is_active=True,
            is_verified=False,
            estate_id=estate_id,
        )

        self.db.add(user)
        await self.db.flush()

        # Log action
        await AuditService.log_action(
            db=self.db,
            action="user_created",
            resource_type="user",
            resource_id=str(user.id),
            new_values={
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
            },
            request=request,
        )

        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def update(
        self, user_id: UUID, user_data: dict, request: Optional[Any] = None
    ) -> Optional[User]:
        """
        Update user data.
        """
        user = await self.get_by_id(user_id)

        if not user:
            return None

        old_values = {
            field: getattr(user, field) for field in user_data.keys() if hasattr(user, field)
        }

        for field, value in user_data.items():
            if hasattr(user, field) and field != "id":
                setattr(user, field, value)

        await self.db.flush()

        # Log action
        await AuditService.log_action(
            db=self.db,
            action="user_updated",
            user_id=user_id,
            resource_type="user",
            resource_id=str(user.id),
            old_values=old_values,
            new_values=user_data,
            request=request,
        )

        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def assign_role(self, user_id: UUID, role_id: int) -> bool:
        """
        Assign a role to a user.

        Creates a UserRole association record to link
        the user to the specified role.

        Args:
            user_id: UUID of the user
            role_id: ID of the role to assign

        Returns:
            True if role was assigned, False if user or role not found
        """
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
        """
        Remove a role from a user.

        Deletes the UserRole association record.

        Args:
            user_id: UUID of the user
            role_id: ID of the role to remove

        Returns:
            True if role was removed, False if association not found
        """
        result = await self.db.execute(
            select(UserRole).where(UserRole.user_id == user_id, UserRole.role_id == role_id)
        )
        user_role = result.scalar_one_or_none()

        if not user_role:
            return False

        await self.db.delete(user_role)
        await self.db.commit()

        return True
