"""Aggregate estate manager dashboard KPIs from live database state."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional
from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import Payment
from app.models.member import Member
from app.models.property import Plot, PlotOwner, Tenant
from app.models.user import User
from app.schemas.dashboard import DashboardActivityItem, DashboardKPIResponse

EXCEL_CONTRIBUTIONS_AS_OF = date(2022, 6, 30)
OPEN_WO_STATUSES = ("pending", "in_progress", "on_hold", "open", "assigned")


class DashboardService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_kpis(self, estate_id: Optional[int]) -> DashboardKPIResponse:
        if estate_id is None:
            return DashboardKPIResponse(contributions_as_of=EXCEL_CONTRIBUTIONS_AS_OF)

        plot_stats = await self._plot_occupancy_stats(estate_id)
        member_stats = await self._member_stats(estate_id)
        tenant_stats = await self._tenant_stats(estate_id)
        wo_stats = await self._work_order_stats(estate_id)
        visitor_stats = await self._visitor_stats(estate_id)
        lease_stats = await self._lease_stats(estate_id)
        activity = await self._recent_activity(estate_id)

        total = plot_stats["total"]
        sold = plot_stats["sold"]
        resident = plot_stats["resident"]
        non_res = plot_stats["non_resident"]
        sold_members = resident + non_res

        return DashboardKPIResponse(
            estate_id=estate_id,
            contributions_as_of=EXCEL_CONTRIBUTIONS_AS_OF,
            total_plots=total,
            sold_plots=sold,
            vacant_plots=plot_stats["vacant"],
            resident_plots=resident,
            non_resident_plots=non_res,
            inventory_occupied_rate=round((sold / total * 100) if total else 0.0, 1),
            live_in_rate=round((resident / sold_members * 100) if sold_members else 0.0, 1),
            active_members=member_stats["active"],
            resident_members=member_stats["resident"],
            non_resident_members=member_stats["non_resident"],
            active_tenants=tenant_stats["active"],
            open_work_orders=wo_stats["open"],
            critical_work_orders=wo_stats["critical"],
            high_priority_work_orders=wo_stats["high"],
            visitors_today=visitor_stats["today"],
            visitors_checked_in=visitor_stats["checked_in"],
            visitors_pending=visitor_stats["pending"],
            leases_expiring_30d=lease_stats["count"],
            expiring_lease_summary=lease_stats["summary"],
            recent_activity=activity,
        )

    async def _estate_plot_filter(self, estate_id: int):
        owned = (
            select(PlotOwner.plot_id)
            .join(Member, Member.id == PlotOwner.member_id)
            .where(Member.estate_id == estate_id)
        )
        occ_type = Plot.coordinates.op("->>")("occupancy_type")
        vacant_inventory = and_(Plot.coordinates.isnot(None), occ_type == "vacant")
        return or_(Plot.id.in_(owned), vacant_inventory)

    async def _plot_occupancy_stats(self, estate_id: int) -> dict[str, int]:
        plot_filter = await self._estate_plot_filter(estate_id)
        occ = Plot.coordinates.op("->>")("occupancy_type")

        result = await self.db.execute(
            select(
                func.count(Plot.id),
                func.count().filter(Plot.status == "occupied"),
                func.count().filter(occ == "resident"),
                func.count().filter(occ == "non_resident"),
                func.count().filter(occ == "vacant"),
            ).where(plot_filter)
        )
        row = result.one()
        return {
            "total": int(row[0] or 0),
            "sold": int(row[1] or 0),
            "resident": int(row[2] or 0),
            "non_resident": int(row[3] or 0),
            "vacant": int(row[4] or 0),
        }

    async def _member_stats(self, estate_id: int) -> dict[str, int]:
        occ = Member.emergency_contact.op("->")("excel_workbook").op("->>")("occupancy_type")
        result = await self.db.execute(
            select(
                func.count().filter(Member.status == "active"),
                func.count().filter(and_(Member.status == "active", occ == "resident")),
                func.count().filter(and_(Member.status == "active", occ == "non_resident")),
            ).where(Member.estate_id == estate_id)
        )
        row = result.one()
        return {
            "active": int(row[0] or 0),
            "resident": int(row[1] or 0),
            "non_resident": int(row[2] or 0),
        }

    async def _tenant_stats(self, estate_id: int) -> dict[str, int]:
        result = await self.db.execute(
            select(func.count(Tenant.id))
            .join(Member, Member.id == Tenant.member_id)
            .where(Member.estate_id == estate_id, Tenant.status == "active")
        )
        return {"active": int(result.scalar() or 0)}

    async def _work_order_stats(self, estate_id: int) -> dict[str, int]:
        zeros = {"open": 0, "critical": 0, "high": 0}
        try:
            async with self.db.begin_nested():
                result = await self.db.execute(
                    text("""
                        SELECT
                          COUNT(*) FILTER (WHERE wo.status NOT IN ('completed', 'closed')),
                          COUNT(*) FILTER (
                            WHERE wo.status NOT IN ('completed', 'closed')
                            AND wo.priority = 'critical'
                          ),
                          COUNT(*) FILTER (
                            WHERE wo.status NOT IN ('completed', 'closed')
                            AND wo.priority = 'high'
                          )
                        FROM maintenance_work_orders wo
                        INNER JOIN maintenance_requests mr ON mr.id = wo.request_id
                        WHERE mr.estate_id = :estate_id
                        """),
                    {"estate_id": estate_id},
                )
                row = result.one()
                return {
                    "open": int(row[0] or 0),
                    "critical": int(row[1] or 0),
                    "high": int(row[2] or 0),
                }
        except Exception:
            pass
        try:
            async with self.db.begin_nested():
                result = await self.db.execute(
                    text("""
                        SELECT COUNT(*) FROM maintenance_requests
                        WHERE estate_id = :estate_id AND status NOT IN ('completed', 'closed')
                        """),
                    {"estate_id": estate_id},
                )
                open_count = int(result.scalar() or 0)
                return {"open": open_count, "critical": 0, "high": 0}
        except Exception:
            return zeros

    async def _visitor_stats(self, estate_id: int) -> dict[str, int]:
        try:
            async with self.db.begin_nested():
                return await self._visitor_stats_inner(estate_id)
        except Exception:
            return {"today": 0, "checked_in": 0, "pending": 0}

    async def _visitor_stats_inner(self, estate_id: int) -> dict[str, int]:
        from app.models.visitor import VisitorRegistration

        today = datetime.now(timezone.utc).date()
        start = datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc)
        end = start + timedelta(days=1)

        day_filter = and_(
            Member.estate_id == estate_id,
            VisitorRegistration.expected_check_in >= start,
            VisitorRegistration.expected_check_in < end,
        )

        today_count = int(
            (
                await self.db.execute(
                    select(func.count(VisitorRegistration.id))
                    .join(Member, Member.id == VisitorRegistration.host_member_id)
                    .where(day_filter)
                )
            ).scalar()
            or 0
        )
        checked = int(
            (
                await self.db.execute(
                    select(func.count(VisitorRegistration.id))
                    .join(Member, Member.id == VisitorRegistration.host_member_id)
                    .where(day_filter, VisitorRegistration.status == "checked_in")
                )
            ).scalar()
            or 0
        )
        pending = int(
            (
                await self.db.execute(
                    select(func.count(VisitorRegistration.id))
                    .join(Member, Member.id == VisitorRegistration.host_member_id)
                    .where(
                        day_filter,
                        VisitorRegistration.status.in_(("pending", "approved")),
                    )
                )
            ).scalar()
            or 0
        )
        return {"today": today_count, "checked_in": checked, "pending": pending}

    async def _lease_stats(self, estate_id: int) -> dict[str, Any]:
        try:
            async with self.db.begin_nested():
                return await self._lease_stats_inner(estate_id)
        except Exception:
            return {"count": 0, "summary": None}

    async def _lease_stats_inner(self, estate_id: int) -> dict[str, Any]:
        horizon = date.today() + timedelta(days=30)
        lease_filter = and_(
            Member.estate_id == estate_id,
            Tenant.status == "active",
            Tenant.lease_end.isnot(None),
            Tenant.lease_end <= horizon,
            Tenant.lease_end >= date.today(),
        )
        count_result = await self.db.execute(
            select(func.count(Tenant.id))
            .join(Member, Member.id == Tenant.member_id)
            .where(lease_filter)
        )
        total = int(count_result.scalar() or 0)

        result = await self.db.execute(
            select(Plot.plot_number)
            .join(Tenant, Tenant.plot_id == Plot.id)
            .join(Member, Member.id == Tenant.member_id)
            .where(lease_filter)
            .order_by(Tenant.lease_end.asc())
            .limit(5)
        )
        plots = [str(r[0]) for r in result.all()]
        summary = None
        if plots:
            summary = ", ".join(f"Plot {p}" for p in plots[:3])
            if total > 3:
                summary += f" +{total - 3} more"
        return {"count": total, "summary": summary}

    async def _recent_activity(self, estate_id: int) -> list[DashboardActivityItem]:
        items: list[DashboardActivityItem] = []

        pay_rows = await self.db.execute(
            select(Payment, User.first_name, User.last_name)
            .join(Member, Member.id == Payment.member_id)
            .join(User, User.id == Member.id)
            .where(Payment.estate_id == estate_id)
            .order_by(Payment.payment_date.desc())
            .limit(4)
        )
        for payment, first, last in pay_rows.all():
            name = f"{first or ''} {last or ''}".strip() or "Member"
            items.append(
                DashboardActivityItem(
                    id=f"pay-{payment.id}",
                    kind="payment",
                    message=f"Payment KES {float(payment.amount):,.0f} — {name}",
                    occurred_at=payment.created_at or datetime.now(timezone.utc),
                    href="/financial-management",
                )
            )

        try:
            async with self.db.begin_nested():
                req_rows = await self.db.execute(
                    text("""
                        SELECT id, title, issue_type, requested_at, status
                        FROM maintenance_requests
                        WHERE estate_id = :estate_id
                        ORDER BY requested_at DESC NULLS LAST
                        LIMIT 4
                        """),
                    {"estate_id": estate_id},
                )
                for row in req_rows.mappings():
                    title = row.get("title") or row.get("issue_type") or "Maintenance"
                    items.append(
                        DashboardActivityItem(
                            id=f"mreq-{row['id']}",
                            kind="maintenance",
                            message=f"{title} — {row.get('status', 'open')}",
                            occurred_at=row.get("requested_at") or datetime.now(timezone.utc),
                            href="/maintenance-work-orders",
                        )
                    )
        except Exception:
            pass

        items.sort(key=lambda x: x.occurred_at, reverse=True)
        return items[:8]


__all__ = ["DashboardService", "EXCEL_CONTRIBUTIONS_AS_OF"]
