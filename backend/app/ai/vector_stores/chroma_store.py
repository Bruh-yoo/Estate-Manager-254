"""ChromaDB vector store implementation for local development."""

import logging
from typing import Any

from .base import VectorStore, VectorStoreConfig

logger = logging.getLogger(__name__)


class ChromaVectorStore(VectorStore):
    """ChromaDB vector store implementation for local development/testing."""

    def __init__(self, config: VectorStoreConfig):
        super().__init__(config)
        self._client: Any = None
        self._collections: dict[str, Any] = {}

    async def initialize(self) -> None:
        """Initialize ChromaDB client."""
        if self._initialized:
            return

        try:
            import chromadb
        except ImportError as exc:
            raise RuntimeError("chromadb package required for ChromaVectorStore") from exc

        # Use persistent client
        self._client = chromadb.PersistentClient(
            path=self.config.extra_config.get("persist_path", "./chroma_data")
        )

        self._initialized = True
        logger.info("ChromaDB client initialized (persistent mode)")

    async def health_check(self) -> bool:
        """Check ChromaDB availability."""
        if not self._initialized:
            await self.initialize()

        try:
            return self._client is not None
        except Exception as e:
            logger.error(f"ChromaDB health check failed: {e}")
            return False

    async def create_collection(
        self,
        name: str,
        schema: dict[str, Any],
    ) -> None:
        """Create ChromaDB collection."""
        if not self._initialized:
            await self.initialize()

        try:
            if name in self._collections:
                logger.info(f"Collection '{name}' already exists")
                return

            collection = self._client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"},
            )
            self._collections[name] = collection
            logger.info(f"Created ChromaDB collection: {name}")

        except Exception as e:
            logger.error(f"Failed to create collection '{name}': {e}")
            raise

    async def collection_exists(self, name: str) -> bool:
        """Check if collection exists."""
        if not self._initialized:
            await self.initialize()

        try:
            self._client.get_collection(name)
            return True
        except Exception:
            return False

    async def upsert(
        self,
        collection: str,
        vectors: list[dict[str, Any]],
    ) -> list[str]:
        """Upsert vectors into ChromaDB."""
        if not self._initialized:
            await self.initialize()

        if not vectors:
            return []

        try:
            if collection not in self._collections:
                col = self._client.get_or_create_collection(
                    name=collection,
                    metadata={"hnsw:space": "cosine"},
                )
                self._collections[collection] = col
            else:
                col = self._collections[collection]

            ids = []
            embeddings = []
            metadatas = []

            for vector_obj in vectors:
                vector_id = vector_obj.get("id")
                embedding = vector_obj.get("vector")
                metadata = vector_obj.get("metadata", {})

                if not vector_id or not embedding:
                    logger.warning("Skipping vector: missing id or embedding")
                    continue

                ids.append(vector_id)
                embeddings.append(embedding)
                metadatas.append(metadata)

            col.upsert(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas,
            )

            logger.info(f"Upserted {len(ids)} vectors into {collection}")
            return ids

        except Exception as e:
            logger.error(f"ChromaDB upsert failed: {e}")
            raise

    async def delete(
        self,
        collection: str,
        ids: list[str],
    ) -> None:
        """Delete vectors by ID."""
        if not self._initialized:
            await self.initialize()

        try:
            if collection not in self._collections:
                col = self._client.get_collection(collection)
                self._collections[collection] = col
            else:
                col = self._collections[collection]

            col.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} vectors from {collection}")

        except Exception as e:
            logger.error(f"ChromaDB delete failed: {e}")
            raise

    async def update_metadata(
        self,
        collection: str,
        vector_id: str,
        metadata: dict[str, Any],
    ) -> None:
        """Update metadata for a vector."""
        if not self._initialized:
            await self.initialize()

        try:
            if collection not in self._collections:
                col = self._client.get_collection(collection)
                self._collections[collection] = col
            else:
                col = self._collections[collection]

            # Get existing vector
            result = col.get(ids=[vector_id])
            if not result or not result["ids"]:
                raise ValueError(f"Vector {vector_id} not found")

            # Update metadata
            col.update(
                ids=[vector_id],
                metadatas=[metadata],
            )

            logger.info(f"Updated metadata for vector {vector_id}")

        except Exception as e:
            logger.error(f"Metadata update failed: {e}")
            raise

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        k: int = 5,
        filters: dict[str, Any] | None = None,
        score_threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        """Similarity search in ChromaDB."""
        if not self._initialized:
            await self.initialize()

        try:
            if collection not in self._collections:
                col = self._client.get_collection(collection)
                self._collections[collection] = col
            else:
                col = self._collections[collection]

            # Build where filter for tenant isolation
            where_filter = None
            if filters and "organizationId" in filters:
                where_filter = {"organizationId": {"$eq": filters["organizationId"]}}

            # Perform search
            results = col.query(
                query_embeddings=[query_vector],
                n_results=k,
                where=where_filter,
            )

            # Process results
            search_results = []
            if results and results["ids"] and len(results["ids"]) > 0:
                for i, vector_id in enumerate(results["ids"][0]):
                    metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                    distance = results["distances"][0][i] if results["distances"] else 0

                    search_results.append(
                        {
                            "id": vector_id,
                            "score": 1 - (distance / 2),  # Convert distance to similarity
                            "metadata": metadata,
                        }
                    )

            return search_results

        except Exception as e:
            logger.error(f"ChromaDB search failed: {e}")
            raise

    async def count(self, collection: str) -> int:
        """Count vectors in collection."""
        if not self._initialized:
            await self.initialize()

        try:
            if collection not in self._collections:
                col = self._client.get_collection(collection)
                self._collections[collection] = col
            else:
                col = self._collections[collection]

            return int(col.count())
        except Exception as e:
            logger.error(f"ChromaDB count failed: {e}")
            return 0

    async def get(
        self,
        collection: str,
        vector_id: str,
    ) -> dict[str, Any] | None:
        """Get vector by ID."""
        if not self._initialized:
            await self.initialize()

        try:
            if collection not in self._collections:
                col = self._client.get_collection(collection)
                self._collections[collection] = col
            else:
                col = self._collections[collection]

            result = col.get(ids=[vector_id])
            if not result or not result["ids"]:
                return None

            metadata = result["metadatas"][0] if result["metadatas"] else {}
            embedding = result["embeddings"][0] if result["embeddings"] else None

            return {
                "id": vector_id,
                "embedding": embedding,
                "metadata": metadata,
            }
        except Exception as e:
            logger.error(f"ChromaDB get failed: {e}")
            return None

    async def list_collections(self) -> list[str]:
        """List all collections."""
        if not self._initialized:
            await self.initialize()

        try:
            collections = self._client.list_collections()
            return [c.name for c in collections]
        except Exception as e:
            logger.error(f"List collections failed: {e}")
            return []

    async def delete_collection(self, name: str) -> None:
        """Delete collection."""
        if not self._initialized:
            await self.initialize()

        try:
            self._client.delete_collection(name)
            if name in self._collections:
                del self._collections[name]
            logger.info(f"Deleted collection: {name}")
        except Exception as e:
            logger.error(f"Delete collection failed: {e}")
            raise

    async def close(self) -> None:
        """Close ChromaDB client."""
        self._collections.clear()
        self._initialized = False


__all__ = ["ChromaVectorStore"]
