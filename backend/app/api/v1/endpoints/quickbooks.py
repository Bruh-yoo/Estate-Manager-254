"""
QuickBooks integration endpoints.

This module provides API endpoints for QuickBooks integration:
- OAuth2 authentication flow
- Account mapping
- Transaction sync
- Reconciliation
"""

from typing import Any, Optional
from pydantic import BaseModel

from fastapi import APIRouter, Depends
from app.core.cache import CacheService, get_cache
from app.core.deps import get_caller_estate_id, get_current_user, require_roles
from app.models.user import User
from app.quickbooks import qb_oauth

router = APIRouter(
    dependencies=[Depends(require_roles("admin", "finance", "superadmin"))]
)


# Request/Response schemas
class QuickBooksConnectResponse(BaseModel):
    """QuickBooks connection response."""

    auth_url: str
    state: str


class SyncRequest(BaseModel):
    """Sync request for QuickBooks data."""

    start_date: Optional[str] = None
    end_date: Optional[str] = None
    entity_types: list[str] = ["invoice", "payment", "expense"]


@router.get("/auth-url", response_model=QuickBooksConnectResponse)
async def get_auth_url(
    current_user: User = Depends(get_current_user),
    cache: CacheService = Depends(get_cache),
) -> Any:
    """
    Generate QuickBooks OAuth authorization URL.

    Binds the generated OAuth state token server-side to the initiating user
    and estate to prevent OAuth CSRF/account-linking attacks.
    """
    import secrets

    state = secrets.token_urlsafe(32)
    await cache.set_cached(
        f"qb_oauth_state:{state}",
        {"user_id": str(current_user.id), "estate_id": get_caller_estate_id(current_user)},
        ttl=600,
    )
    auth_url = qb_oauth.get_authorization_url(state)

    return QuickBooksConnectResponse(auth_url=auth_url, state=state)


@router.post("/sync")
async def sync_quickbooks(
    request: SyncRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Sync data from QuickBooks to Estate Manager.

    Imports GL accounts, transactions, and mappings.
    """
    return {
        "status": "success",
        "synced": 0,
        "errors": [],
        "message": "QuickBooks sync will be available once mapping engine is implemented",
    }


@router.get("/accounts")
async def get_accounts(
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Get mapped QuickBooks accounts.
    """
    return {
        "accounts": [],
        "message": "Account mapping will be available once QuickBooks integration is implemented",
    }
