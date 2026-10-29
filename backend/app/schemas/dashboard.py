"""Dashboard KPI schemas (estate manager overview)."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class DashboardActivityItem(BaseModel):
    id: str
    kind: str
    message: str
    occurred_at: datetime
    href: str


class DashboardKPIResponse(BaseModel):
    """Live counts from DB (Excel-imported plots/members + operational data)."""

    estate_id: Optional[int] = None
    contributions_as_of: Optional[date] = Field(
        None,
        description="As-of date from consolidated contributions workbook (Excel import)",
    )

    total_plots: int = 0
    sold_plots: int = 0
    vacant_plots: int = 0
    resident_plots: int = 0
    non_resident_plots: int = 0
    inventory_occupied_rate: float = 0.0
    live_in_rate: float = 0.0

    active_members: int = 0
    resident_members: int = 0
    non_resident_members: int = 0
    active_tenants: int = 0

    open_work_orders: int = 0
    critical_work_orders: int = 0
    high_priority_work_orders: int = 0

    visitors_today: int = 0
    visitors_checked_in: int = 0
    visitors_pending: int = 0

    leases_expiring_30d: int = 0
    expiring_lease_summary: Optional[str] = None

    recent_activity: list[DashboardActivityItem] = Field(default_factory=list)
