"""Weaviate vector store implementation using the v4 client API."""

import json
import logging
from typing import Any

from .base import VectorStore, VectorStoreConfig

logger = logging.getLogger(__name__)

DEFAULT_COLLECTION = "EstateDocuments"


class WeaviateVectorStore(VectorStore):
    """Weaviate vector store implementation using the supported v4 client."""

    def __init__(self, config: VectorStoreConfig):
        super().__init__(config)
        self._client: Any = None

    async def initialize(self) -> None:
        """Initialize Weaviate v4 client and ensure collection exists."""
        if self._initialized:
            return
        try:
            import weaviate
            from weaviate.classes.init import Auth
        except ImportError as exc:
            raise RuntimeError("weaviate-client package required for WeaviateVectorStore") from exc
        host = self.config.url.replace("http://", "").replace("https://", "").split(":")[0]
        port = int(self.config.url.split(":")[-1]) if ":" in self.config.url else 8080
        connect_kwargs: dict[str, Any] = {}
        if self.config.api_key:
            connect_kwargs["auth_credentials"] = Auth.api_key(self.config.api_key)
        self._client = weaviate.connect_to_local(host=host, port=port, **connect_kwargs)
        if not self._client.collections.exists(DEFAULT_COLLECTION):
            from weaviate.classes.config import Configure, DataType, Property, Tokenization

            self._client.collections.create(
                name=DEFAULT_COLLECTION,
                description="Estate Manager RAG knowledge base documents",
                vectorizer_config=Configure.Vectorizer.none(),
                properties=[
                    Property(name="title", data_type=DataType.TEXT),
                    Property(name="content", data_type=DataType.TEXT),
                    Property(name="category", data_type=DataType.TEXT),
                    Property(name="source", data_type=DataType.TEXT),
                    # CRITICAL: organizationId MUST use FIELD tokenization (exact match).
                    # Default WORD tokenization splits "ORG-A"/"ORG-B" into shared tokens
                    # (e.g. "org"), causing cross-tenant Equal-filter matches. Confirmed
                    # live cross-tenant data leak found during Gate 3 acceptance testing.
                    Property(
                        name="organizationId",
                        data_type=DataType.TEXT,
                        tokenization=Tokenization.FIELD,
                    ),
                    Property(name="metadata_json", data_type=DataType.TEXT),
                ],
            )
            logger.info("Created Weaviate collection: %s", DEFAULT_COLLECTION)
        self._initialized = True
        logger.info("Weaviate v4 client initialized at %s", self.config.url)

    async def health_check(self) -> bool:
        """Check Weaviate connectivity and readiness."""
        if not self._initialized:
            await self.initialize()
        try:
            if self._client is None:
                return False
            return bool(self._client.is_ready())
        except Exception as e:
            logger.error("Weaviate health check failed: %s", e)
            return False

    async def create_collection(self, name: str, schema: dict[str, Any]) -> None:
        """Create Weaviate collection."""
        if not self._initialized:
            await self.initialize()
        if self._client.collections.exists(name):
            logger.info("Collection already exists: %s", name)
            return
        from weaviate.classes.config import Configure, DataType, Property, Tokenization

        properties = [
            Property(
                name=p.get("name", ""),
                data_type=DataType.TEXT,
                # organizationId (and other *Id exact-match fields) must use FIELD
                # tokenization to prevent cross-tenant filter leakage via WORD tokenization.
                tokenization=(
                    Tokenization.FIELD
                    if p.get("name", "").lower().endswith("id")
                    else Tokenization.WORD
                ),
            )
            for p in schema.get("properties", [])
        ]
        self._client.collections.create(
            name=name,
            description=schema.get("description", f"{name} collection"),
            vectorizer_config=Configure.Vectorizer.none(),
            properties=properties,
        )
        logger.info("Created collection: %s", name)

    async def collection_exists(self, name: str) -> bool:
        """Check if collection exists."""
        if not self._initialized:
            await self.initialize()
        try:
            return bool(self._client.collections.exists(name))
        except Exception as e:
            logger.error("collection_exists check failed: %s", e)
            return False

    async def upsert(self, collection: str, vectors: list[dict[str, Any]]) -> list[str]:
        """Insert or update vectors in collection."""
        if not self._initialized:
            await self.initialize()
        if not vectors:
            return []
        col = self._client.collections.get(collection)
        inserted_ids: list[str] = []
        with col.batch.dynamic() as batch:
            for vector_obj in vectors:
                vector_id = str(vector_obj.get("id", ""))
                embedding = vector_obj.get("vector", [])
                metadata = vector_obj.get("metadata", {})
                properties = {
                    "title": metadata.get("title", ""),
                    "content": metadata.get("content", ""),
                    "category": metadata.get("category", ""),
                    "source": metadata.get("source", ""),
                    "organizationId": metadata.get("organizationId", ""),
                    "metadata_json": json.dumps(metadata),
                }
                batch.add_object(properties=properties, vector=embedding, uuid=vector_id)
                inserted_ids.append(vector_id)
        logger.info("Upserted %d vectors into '%s'", len(inserted_ids), collection)
        return inserted_ids

    async def delete(self, collection: str, ids: list[str]) -> None:
        """Delete vectors by ID."""
        if not self._initialized:
            await self.initialize()
        col = self._client.collections.get(collection)
        for vector_id in ids:
            col.data.delete_by_id(vector_id)
        logger.info("Deleted %d vectors from '%s'", len(ids), collection)

    async def update_metadata(
        self, collection: str, vector_id: str, metadata: dict[str, Any]
    ) -> None:
        """Update metadata for a vector without re-indexing."""
        if not self._initialized:
            await self.initialize()
        col = self._client.collections.get(collection)
        col.data.update(
            uuid=vector_id,
            properties={
                "title": metadata.get("title", ""),
                "content": metadata.get("content", ""),
                "category": metadata.get("category", ""),
                "source": metadata.get("source", ""),
                "organizationId": metadata.get("organizationId", ""),
                "metadata_json": json.dumps(metadata),
            },
        )

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        k: int = 5,
        filters: dict[str, Any] | None = None,
        score_threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        """Similarity search in collection with tenant isolation."""
        if not self._initialized:
            await self.initialize()
        from weaviate.classes.query import Filter, MetadataQuery

        col = self._client.collections.get(collection)
        where_filter = None
        if filters:
            parts = [
                Filter.by_property(key).equal(val)
                for key, val in filters.items()
                if val is not None
            ]
            if len(parts) == 1:
                where_filter = parts[0]
            elif len(parts) > 1:
                where_filter = parts[0]
                for flt in parts[1:]:
                    where_filter = where_filter & flt
        # NOTE: return_properties intentionally omitted (not hardcoded). Different
        # callers (RAGService vs. raw VectorStore tests) use different schemas
        # (e.g. "documentType" vs "category"). Hardcoding a fixed property list
        # here previously caused a live "no such prop" gRPC failure when RAGService's
        # actual schema (documentId/sourceType/documentType/etc.) diverged from the
        # list assumed in this method. Omitting return_properties makes Weaviate
        # return all properties configured on the collection.
        response = col.query.near_vector(
            near_vector=query_vector,
            limit=k,
            return_metadata=MetadataQuery(distance=True, score=True),
            filters=where_filter,
        )
        results = []
        for obj in response.objects:
            dist = obj.metadata.distance if obj.metadata else None
            score = obj.metadata.score if obj.metadata else None
            if score is None and dist is not None:
                score = 1.0 - dist
            if score_threshold is not None and score is not None and score < score_threshold:
                continue
            props = obj.properties or {}
            results.append(
                {
                    "id": str(obj.uuid),
                    "title": props.get("title", ""),
                    "content": props.get("content", ""),
                    "category": props.get("category", ""),
                    "source": props.get("source", ""),
                    "organizationId": props.get("organizationId", ""),
                    "metadata": json.loads(props.get("metadata_json", "{}")),
                    "score": score,
                }
            )
        return results

    async def count(self, collection: str) -> int:
        """Count vectors in collection."""
        if not self._initialized:
            await self.initialize()
        col = self._client.collections.get(collection)
        response = col.aggregate.over_all(total_count=True)
        return response.total_count or 0

    async def get(self, collection: str, vector_id: str) -> dict[str, Any] | None:
        """Get vector by ID."""
        if not self._initialized:
            await self.initialize()
        col = self._client.collections.get(collection)
        try:
            response = col.query.fetch_object_by_id(
                uuid=vector_id,
                return_properties=[
                    "title",
                    "content",
                    "category",
                    "source",
                    "organizationId",
                    "metadata_json",
                ],
            )
            if response is None:
                return None
            props = response.properties or {}
            return {
                "id": vector_id,
                "title": props.get("title", ""),
                "content": props.get("content", ""),
                "category": props.get("category", ""),
                "source": props.get("source", ""),
                "organizationId": props.get("organizationId", ""),
                "metadata": json.loads(props.get("metadata_json", "{}")),
            }
        except Exception as e:
            logger.error("Get failed for '%s': %s", vector_id, e)
            return None

    async def list_collections(self) -> list[str]:
        """List all collections."""
        if not self._initialized:
            await self.initialize()
        collections = self._client.collections.list_all()
        if isinstance(collections, dict):
            return list(collections.keys())
        return list(collections)

    async def delete_collection(self, name: str) -> None:
        """Delete collection."""
        if not self._initialized:
            await self.initialize()
        self._client.collections.delete(name)
        logger.info("Deleted collection: %s", name)

    async def close(self) -> None:
        """Close Weaviate client."""
        if self._client:
            self._client.close()
            self._initialized = False


__all__ = ["DEFAULT_COLLECTION", "WeaviateVectorStore"]
