"""Health check and readiness endpoints for AI service."""

import logging
from fastapi import APIRouter

from app.ai.services.rag import rag_service
from app.core.ai_config import ai_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/ai")
async def ai_service_health():
    """Check AI service health including vector store."""
    try:
        health = await rag_service.health_check()
        status_code = 200 if health["status"] == "healthy" else 503
        return {
            "status": health["status"],
            "service": "ai",
            "vector_store": health.get("vector_store"),
            "vector_store_ready": health.get("vector_store_ready"),
            "collection_exists": health.get("collection_exists"),
        }, status_code
    except Exception as e:
        logger.error(f"AI service health check failed: {e}")
        return {
            "status": "unhealthy",
            "service": "ai",
            "error": str(e),
        }, 503


@router.get("/ai/ready")
async def ai_service_ready():
    """Check if AI service is ready for requests."""
    try:
        await rag_service.initialize()
        health = await rag_service.health_check()
        
        if health["status"] != "healthy":
            return {"ready": False, "reason": "Vector store not ready"}, 503
        
        return {"ready": True}, 200
    except Exception as e:
        logger.error(f"AI readiness check failed: {e}")
        return {"ready": False, "reason": str(e)}, 503


__all__ = ["router"]
