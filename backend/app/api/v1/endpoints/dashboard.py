"""Estate manager dashboard KPIs (live counts, no demo data)."""

from typing import Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_request_estate_id, require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.dashboard import DashboardKPIResponse
from app.services.dashboard import DashboardService

router = APIRouter()


@router.get("/kpis", response_model=DashboardKPIResponse)
async def get_dashboard_kpis(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("members:read")),
) -> Any:
    """
    Live dashboard metrics for the caller's estate.

    Plot occupancy/residency counts come from Excel import metadata
    (``plots.coordinates.occupancy_type`` and member profiles).
    """
    estate_id = get_request_estate_id(request, current_user)
    service = DashboardService(db)
    return await service.get_kpis(estate_id)
