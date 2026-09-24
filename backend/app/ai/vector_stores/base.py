"""Base vector store interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional
import json


@dataclass
class VectorStoreConfig:
    """Configuration for vector store."""

    provider: str = "weaviate"  # weaviate or chroma
    url: str = "http://localhost:8080"
    api_key: Optional[str] = None
    timeout: int = 30
    batch_size: int = 100
    embedding_dim: int = 1536  # OpenAI text-embedding-ada-002
    extra_config: dict[str, Any] = field(default_factory=dict)


class VectorStore(ABC):
    """Abstract base class for vector store implementations."""

    def __init__(self, config: VectorStoreConfig):
        self.config = config
        self._initialized = False

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize vector store connection and schema."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if vector store is reachable and healthy."""
        pass

    @abstractmethod
    async def create_collection(
        self,
        name: str,
        schema: dict[str, Any],
    ) -> None:
        """Create a collection/class with schema."""
        pass

    @abstractmethod
    async def collection_exists(self, name: str) -> bool:
        """Check if collection exists."""
        pass

    @abstractmethod
    async def upsert(
        self,
        collection: str,
        vectors: list[dict[str, Any]],
    ) -> list[str]:
        """
        Insert or update vectors in collection.

        Args:
            collection: Collection name
            vectors: List of vector objects with 'id', 'vector', 'metadata' keys

        Returns:
            List of inserted/updated IDs
        """
        pass

    @abstractmethod
    async def delete(
        self,
        collection: str,
        ids: list[str],
    ) -> None:
        """Delete vectors by ID."""
        pass

    @abstractmethod
    async def update_metadata(
        self,
        collection: str,
        vector_id: str,
        metadata: dict[str, Any],
    ) -> None:
        """Update metadata for a vector without re-indexing."""
        pass

    @abstractmethod
    async def search(
        self,
        collection: str,
        query_vector: list[float],
        k: int = 5,
        filters: Optional[dict[str, Any]] = None,
        score_threshold: Optional[float] = None,
    ) -> list[dict[str, Any]]:
        """
        Similarity search in collection.

        Args:
            collection: Collection name
            query_vector: Query embedding vector
            k: Number of results to return
            filters: Optional metadata filters (e.g., {"organizationId": "org-123"})
            score_threshold: Optional minimum similarity score

        Returns:
            List of result objects with 'id', 'score', 'metadata'
        """
        pass

    @abstractmethod
    async def count(self, collection: str) -> int:
        """Count vectors in collection."""
        pass

    @abstractmethod
    async def get(
        self,
        collection: str,
        vector_id: str,
    ) -> Optional[dict[str, Any]]:
        """Get vector by ID."""
        pass

    @abstractmethod
    async def list_collections(self) -> list[str]:
        """List all collection names."""
        pass

    @abstractmethod
    async def delete_collection(self, name: str) -> None:
        """Delete entire collection."""
        pass

    async def close(self) -> None:
        """Close connections and cleanup resources."""
        pass


__all__ = ["VectorStore", "VectorStoreConfig"]
