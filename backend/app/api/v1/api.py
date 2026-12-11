"""
API v1 router.

This module creates the main API router for version 1 of the Estate Manager API.
All endpoint routers are included here with their respective prefixes.

The API follows RESTful conventions:
- GET /resource - List resources
- GET /resource/{id} - Get specific resource
- POST /resource - Create new resource
- PUT /resource/{id} - Update resource
- DELETE /resource/{id} - Delete resource
"""
from app.api.v1.endpoints import health_ai

from app.api.v1.endpoints import (
    auth,
    members,
    properties,
    contributions,
    payments,
    finance,
    maintenance,
    security,
    governance,
    ai,
    excel,
    quickbooks,
    advanced_ai,
    password_reset,
    visitor,
    communications,
    gate,
    ai_estategpt,
    estates,
    dashboard,
    audit,
    admin,
)
from fastapi import APIRouter

# Create the main API router
# All routes from included routers will be prefixed with /api/v1
api_router = APIRouter()

# Include all endpoint routers
# Each router is mounted at its respective prefix
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(password_reset.router, prefix="/auth", tags=["auth"])
api_router.include_router(members.router, prefix="/members", tags=["members"])
api_router.include_router(properties.router, prefix="/properties", tags=["properties"])
api_router.include_router(
    contributions.router, prefix="/contributions", tags=["contributions"]
)
api_router.include_router(payments.router, prefix="/payments", tags=["payments"])
api_router.include_router(finance.router, prefix="/finance", tags=["finance"])
api_router.include_router(estates.router, prefix="/estates", tags=["estates"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(
    maintenance.router, prefix="/maintenance", tags=["maintenance"]
)
api_router.include_router(security.router, prefix="/security", tags=["security"])
api_router.include_router(
    governance.router, prefix="/governance", tags=["governance"]
)
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(
    advanced_ai.router, prefix="/ai/advanced", tags=["ai-advanced"]
)
api_router.include_router(excel.router, prefix="/excel", tags=["excel"])
api_router.include_router(
    quickbooks.router, prefix="/quickbooks", tags=["quickbooks"]
)
api_router.include_router(visitor.router, prefix="/visitor", tags=["visitor"])
api_router.include_router(
    communications.router, prefix="/communications", tags=["communications"]
)
api_router.include_router(gate.router, prefix="/gate", tags=["gate"])
api_router.include_router(health_ai.router, tags=["health"])
api_router.include_router(ai_estategpt.router, prefix="/ai", tags=["ai-platform"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
