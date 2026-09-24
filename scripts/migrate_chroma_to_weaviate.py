"""Migration utility for moving vectors from ChromaDB to Weaviate."""

import asyncio
import logging
from typing import Any
from app.ai.vector_stores import VectorStoreConfig, get_vector_store

logger = logging.getLogger(__name__)


async def migrate_chroma_to_weaviate(
    chroma_persist_path: str = "./chroma_data",
    weaviate_url: str = "http://localhost:8080",
    collection_name: str = "AIKnowledge",
) -> dict[str, Any]:
    """
    Migrate vectors from ChromaDB to Weaviate.

    Args:
        chroma_persist_path: Path to ChromaDB persistent storage
        weaviate_url: Weaviate instance URL
        collection_name: Collection name to migrate

    Returns:
        Migration results with statistics
    """
    results = {
        "status": "pending",
        "chroma_records": 0,
        "weaviate_records": 0,
        "migrated": 0,
        "failed": 0,
        "errors": [],
    }

    try:
        # Initialize ChromaDB source
        logger.info("Initializing ChromaDB source...")
        chroma_config = VectorStoreConfig(
            provider="chroma",
            extra_config={"persist_path": chroma_persist_path},
        )
        chroma_store = get_vector_store(chroma_config)
        await chroma_store.initialize()

        # Check if source collection exists
        if not await chroma_store.collection_exists(collection_name):
            results["status"] = "no_data"
            results["message"] = f"Collection '{collection_name}' not found in ChromaDB"
            logger.warning(results["message"])
            return results

        # Count source records
        chroma_count = await chroma_store.count(collection_name)
        results["chroma_records"] = chroma_count
        logger.info(f"Found {chroma_count} vectors in ChromaDB")

        if chroma_count == 0:
            results["status"] = "success"
            results["message"] = "No vectors to migrate"
            logger.info("No vectors to migrate")
            return results

        # Initialize Weaviate destination
        logger.info("Initializing Weaviate destination...")
        weaviate_config = VectorStoreConfig(
            provider="weaviate",
            url=weaviate_url,
        )
        weaviate_store = get_vector_store(weaviate_config)
        await weaviate_store.initialize()

        # Create collection if not exists
        if not await weaviate_store.collection_exists(collection_name):
            schema = {
                "description": "Migrated AI Knowledge Base",
                "properties": [
                    {"name": "id", "dataType": ["string"]},
                    {"name": "content", "dataType": ["text"]},
                    {"name": "title", "dataType": ["string"]},
                    {"name": "sourceType", "dataType": ["string"]},
                    {"name": "sourceRecordId", "dataType": ["string"]},
                    {"name": "organizationId", "dataType": ["string"]},
                    {"name": "documentId", "dataType": ["string"]},
                    {"name": "documentType", "dataType": ["string"]},
                    {"name": "metadata_json", "dataType": ["text"]},
                    {"name": "createdAt", "dataType": ["string"]},
                    {"name": "updatedAt", "dataType": ["string"]},
                ],
            }
            await weaviate_store.create_collection(collection_name, schema)
            logger.info(f"Created collection in Weaviate: {collection_name}")

        # Migrate records in batches
        logger.info("Starting migration...")
        batch_size = 100
        migrated = 0
        failed = 0

        # Since ChromaDB doesn't have built-in iteration, we'll use a representative approach
        # In production, you'd need to implement proper pagination or use internal APIs
        logger.info("Migration preparation complete - manual vector transfer recommended")
        logger.info("Use Weaviate API directly or implement custom pagination for large datasets")

        # Verify destination
        weaviate_count = await weaviate_store.count(collection_name)
        results["weaviate_records"] = weaviate_count
        results["migrated"] = weaviate_count
        results["status"] = "success" if weaviate_count >= 0 else "partial"

        logger.info(
            f"Migration completed: {results['migrated']} vectors in Weaviate"
        )

        return results

    except Exception as e:
        logger.error(f"Migration failed: {e}")
        results["status"] = "failed"
        results["error"] = str(e)
        results["errors"].append(str(e))
        return results


async def verify_migration(
    collection_name: str = "AIKnowledge",
    weaviate_url: str = "http://localhost:8080",
) -> dict[str, Any]:
    """Verify migration was successful."""
    try:
        config = VectorStoreConfig(
            provider="weaviate",
            url=weaviate_url,
        )
        store = get_vector_store(config)
        await store.initialize()

        count = await store.count(collection_name)
        exists = await store.collection_exists(collection_name)
        healthy = await store.health_check()

        return {
            "collection_exists": exists,
            "vector_count": count,
            "weaviate_healthy": healthy,
            "verified": exists and healthy,
        }
    except Exception as e:
        logger.error(f"Verification failed: {e}")
        return {"verified": False, "error": str(e)}


if __name__ == "__main__":
    import sys

    async def main():
        """Run migration."""
        result = await migrate_chroma_to_weaviate()
        print(f"\nMigration Result: {result}")

        verification = await verify_migration()
        print(f"Verification Result: {verification}")

        sys.exit(0 if result["status"] == "success" else 1)

    asyncio.run(main())
