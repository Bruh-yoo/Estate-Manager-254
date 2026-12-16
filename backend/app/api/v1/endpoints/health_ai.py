"""Health check and readiness endpoints for AI service."""

import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.ai.services.rag import rag_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/ai")
async def ai_service_health():
    """Check AI service health including vector store."""
    try:
        health = await rag_service.health_check()
        status_code = 200 if health["status"] == "healthy" else 503
        return JSONResponse(
            status_code=status_code,
            content={
                "status": health["status"],
                "service": "ai",
                "vector_store": health.get("vector_store"),
                "vector_store_ready": health.get("vector_store_ready"),
                "collection_exists": health.get("collection_exists"),
            },
        )
    except Exception as e:
        logger.error("AI service health check failed: %s", e)
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "service": "ai",
            },
        )


@router.get("/ai/ready")
async def ai_service_ready():
    """Check if AI service is ready for requests."""
    try:
        await rag_service.initialize()
        health = await rag_service.health_check()

        if health["status"] != "healthy":
            return JSONResponse(
                status_code=503,
                content={"ready": False, "reason": "Vector store not ready"},
            )

        return JSONResponse(status_code=200, content={"ready": True})
    except Exception as e:
        logger.error("AI readiness check failed: %s", e)
        return JSONResponse(
            status_code=503,
            content={"ready": False, "reason": "AI service unavailable"},
        )


__all__ = ["router"]
