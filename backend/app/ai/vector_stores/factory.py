"""Vector store factory and configuration."""

import logging

from .base import VectorStore, VectorStoreConfig
from .chroma_store import ChromaVectorStore
from .weaviate_store import WeaviateVectorStore

logger = logging.getLogger(__name__)


def get_vector_store(config: VectorStoreConfig) -> VectorStore:
    """Factory function to get appropriate vector store."""
    provider = config.provider.lower()

    if provider == "weaviate":
        return WeaviateVectorStore(config)
    elif provider == "chroma":
        return ChromaVectorStore(config)
    else:
        raise ValueError(f"Unknown vector store provider: {provider}")


__all__ = ["get_vector_store"]
