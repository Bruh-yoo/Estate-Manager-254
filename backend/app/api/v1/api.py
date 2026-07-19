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

from app.api.v1.endpoints import auth, members, properties, contributions, payments
from fastapi import APIRouter

# Create the main API router
# All routes from included routers will be prefixed with /api/v1
api_router = APIRouter()

# Include all endpoint routers
# Each router is mounted at its respective prefix
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(members.router, prefix="/members", tags=["members"])
api_router.include_router(properties.router, prefix="/properties", tags=["properties"])
api_router.include_router(contributions.router, prefix="/contributions", tags=["contributions"])
api_router.include_router(payments.router, prefix="/payments", tags=["payments"])