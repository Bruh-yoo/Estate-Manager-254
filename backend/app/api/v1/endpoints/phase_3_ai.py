"""
PHASE 3 ADVANCED AI ROUTER
Integrates all Phase 3 advanced AI agents into the API pipeline
"""

from fastapi import APIRouter

# Import Phase 3 advanced AI endpoints
from backend.app.api.v1.endpoints.advanced_ai import router as advanced_ai_router

# This module is imported by backend/app/api/v1/api.py
# and registers all Phase 3 advanced AI endpoints

__all__ = ['advanced_ai_router']
