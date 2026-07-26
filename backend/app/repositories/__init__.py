"""
Repository module for data access patterns.

This module exports all repository classes for use in services.
"""

from app.repositories.base import BaseRepository, SQLAlchemyRepository

__all__ = ["BaseRepository", "SQLAlchemyRepository"]
