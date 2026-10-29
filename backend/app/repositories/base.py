"""
Base repository with common CRUD operations.

This module provides the abstract base repository pattern for data access.
The repository pattern separates data access logic from business logic,
making the code more maintainable and testable.

All domain repositories should inherit from BaseRepository and implement
the abstract methods. SQLAlchemyRepository provides a generic implementation.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Generic, Optional, Sequence, Type, TypeVar, cast

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base

# Type variables for generic repository
ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseRepository(ABC, Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """
    Abstract base repository providing common CRUD operations.

    This class defines the interface for all repositories.
    Concrete implementations should inherit and implement abstract methods.

    The repository pattern provides:
    - Separation of data access from business logic
    - Easy mocking for tests
    - Consistent data access patterns
    - Type safety through generics
    """

    def __init__(self, db: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            db: SQLAlchemy async session for database operations
        """
        self.db = db

    @abstractmethod
    async def get(self, id: Any) -> Optional[ModelType]:
        """
        Get a single record by ID.

        Args:
            id: Primary key value

        Returns:
            Model instance if found, None otherwise
        """

    @abstractmethod
    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Sequence[ModelType]:
        """
        Get all records with optional filtering and pagination.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            filters: Optional dictionary of field:value filters

        Returns:
            Sequence of model instances
        """

    @abstractmethod
    async def create(self, data: CreateSchemaType) -> ModelType:
        """
        Create a new record.

        Args:
            data: Pydantic schema with creation data

        Returns:
            Created model instance
        """

    @abstractmethod
    async def update(self, id: Any, data: UpdateSchemaType) -> Optional[ModelType]:
        """
        Update a record by ID.

        Args:
            id: Primary key value
            data: Pydantic schema with update data

        Returns:
            Updated model instance if found, None otherwise
        """

    @abstractmethod
    async def delete(self, id: Any) -> bool:
        """
        Delete a record by ID.

        Args:
            id: Primary key value

        Returns:
            True if deleted, False if not found
        """


class SQLAlchemyRepository(
    BaseRepository[ModelType, CreateSchemaType, UpdateSchemaType],
    Generic[ModelType, CreateSchemaType, UpdateSchemaType],
):
    """
    Generic SQLAlchemy implementation of BaseRepository.

    Provides concrete implementations for common CRUD operations
    using SQLAlchemy's async session.

    Usage:
        class MemberRepository(SQLAlchemyRepository[Member, MemberCreate, MemberUpdate]):
            def __init__(self, db: AsyncSession):
                super().__init__(db, Member)
    """

    def __init__(self, db: AsyncSession, model: Type[ModelType]):
        """
        Initialize repository with database session and model.

        Args:
            db: SQLAlchemy async session
            model: The SQLAlchemy model class
        """
        super().__init__(db)
        self.model: Type[Any] = model

    async def get(self, id: Any) -> Optional[ModelType]:
        """
        Get a single record by ID.

        Args:
            id: Primary key value

        Returns:
            Model instance if found, None otherwise
        """
        result = await self.db.execute(select(self.model).where(getattr(self.model, "id") == id))
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Sequence[ModelType]:
        """
        Get all records with optional filtering and pagination.

        Applies filters as equality conditions on the model.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            filters: Optional dictionary of field:value filters

        Returns:
            Sequence of model instances
        """
        query = select(self.model).offset(skip).limit(limit)

        if filters:
            for field, value in filters.items():
                if hasattr(self.model, field) and value is not None:
                    query = query.where(getattr(self.model, field) == value)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def create(self, data: CreateSchemaType, *, commit: bool = True) -> ModelType:
        """
        Create a new record from schema data.

        Converts the Pydantic schema to a model instance,
        adds it to the session, and commits.

        Args:
            data: Pydantic schema with creation data

        Returns:
            Created model instance
        """
        obj = cast(ModelType, self.model(**data.model_dump()))
        self.db.add(obj)
        if commit:
            await self.db.commit()
            await self.db.refresh(obj)
        else:
            await self.db.flush()
        return obj

    async def update(self, id: Any, data: UpdateSchemaType, *, commit: bool = True) -> Optional[ModelType]:
        """
        Update a record by ID.

        Only updates fields that were explicitly set in the schema.
        Uses exclude_unset to handle partial updates.

        Args:
            id: Primary key value
            data: Pydantic schema with update data

        Returns:
            Updated model instance if found, None otherwise
        """
        obj = await self.get(id)

        if not obj:
            return None

        for field, value in data.model_dump(exclude_unset=True).items():
            if hasattr(obj, field):
                setattr(obj, field, value)

        if commit:
            await self.db.commit()
            await self.db.refresh(obj)
        else:
            await self.db.flush()
        return obj

    async def delete(self, id: Any) -> bool:
        """
        Delete a record by ID.

        Args:
            id: Primary key value

        Returns:
            True if deleted, False if not found
        """
        obj = await self.get(id)

        if not obj:
            return False

        await self.db.delete(obj)
        await self.db.commit()
        return True
