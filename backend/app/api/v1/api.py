"""API v1 router."""

from app.api.v1.endpoints import auth, members, properties, contributions, payments
from fastapi import APIRouter

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(members.router, prefix="/members", tags=["members"])
api_router.include_router(properties.router, prefix="/properties", tags=["properties"])
api_router.include_router(contributions.router, prefix="/contributions", tags=["contributions"])
api_router.include_router(payments.router, prefix="/payments", tags=["payments"])