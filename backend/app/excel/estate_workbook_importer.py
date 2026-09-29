"""
Load consolidated estate workbook rows into domain tables (upsert + audit-friendly).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.excel.estate_workbook import (
    ConsolidatedPlotRow,
    EstateWorkbookParseResult,
    member_number_for_plot,
    owner_name_parts,
    parse_estate_workbook,
    synthetic_member_email,
)
from app.models.finance import Contribution
from app.models.member import Member
from app.models.property import PlotOwner
from app.models.user import User
from app.repositories.member import MemberRepository
from app.schemas.finance import ContributionCreate, ContributionUpdate
from app.schemas.member import MemberCreate, MemberUpdate
from app.schemas.property import PlotCreate, PlotUpdate
from app.services.contribution import ContributionService
from app.services.property import PropertyService
import secrets


DEFAULT_AS_OF = date(2022, 6, 30)

CONTRIBUTION_SPECS = (
    ("EXCEL-OLD160K", "old_160k_balance"),
    ("EXCEL-SVC", "service_charge_balance"),
    ("EXCEL-NEW160K", "new_160k_balance"),
)


class EstateWorkbookImporter:
    """Upsert plots, members, and contribution balances from consolidated Excel."""

    def __init__(self, db: AsyncSession, as_of: date = DEFAULT_AS_OF):
        self.db = db
        self.as_of = as_of
        self.property_service = PropertyService(db)
        self.contribution_service = ContributionService(db)
        self.member_repo = MemberRepository(db)

    async def import_file(self, file_path: str) -> dict[str, Any]:
        parsed = parse_estate_workbook(file_path)
        return await self.import_parsed(parsed)

    async def import_parsed(self, parsed: EstateWorkbookParseResult) -> dict[str, Any]:
        stats = {
            "plots_created": 0,
            "plots_updated": 0,
            "members_created": 0,
            "members_updated": 0,
            "contributions_created": 0,
            "contributions_updated": 0,
            "ownerships_linked": 0,
            "rows_processed": 0,
            "errors": list(parsed.parse_errors),
        }

        for row in parsed.rows:
            try:
                await self._import_row(row, stats)
                stats["rows_processed"] += 1
            except Exception as exc:  # noqa: BLE001 — collect per-row failures for reconciliation
                stats["errors"].append(
                    f"Plot {row.plot_number} (row {row.source_row}): {exc}"
                )

        return {
            "filename": parsed.filename,
            "sheet_name": parsed.sheet_name,
            "header_row": parsed.header_row,
            "total_rows": len(parsed.rows),
            **stats,
        }

    async def _import_row(self, row: ConsolidatedPlotRow, stats: dict[str, Any]) -> None:
        plot, plot_created = await self._upsert_plot(row)
        if plot_created:
            stats["plots_created"] += 1
        else:
            stats["plots_updated"] += 1

        member, member_created = await self._upsert_member(row)
        if member_created:
            stats["members_created"] += 1
        else:
            stats["members_updated"] += 1

        linked = await self._ensure_ownership(plot.id, member.id)
        if linked:
            stats["ownerships_linked"] += 1

        for prefix, attr in CONTRIBUTION_SPECS:
            balance = getattr(row, attr)
            created, updated = await self._upsert_contribution(
                plot_id=plot.id,
                member_id=member.id,
                reference=f"{prefix}-{row.plot_number}",
                balance=balance,
            )
            stats["contributions_created"] += int(created)
            stats["contributions_updated"] += int(updated)

    async def _upsert_plot(self, row: ConsolidatedPlotRow) -> tuple[Any, bool]:
        plot_number = row.plot_number
        block = f"Zone-{row.zone}" if row.zone else "General"
        status = "occupied" if row.owner_name else "available"
        amenities = None
        if row.remark:
            amenities = [row.remark]

        existing = await self.property_service.get_plot_by_number(plot_number)
        if existing:
            update = PlotUpdate(
                block=block,
                category="residential",
                status=status,
                amenities=amenities,
            )
            await self.property_service.update_plot(existing.id, update)
            return existing, False

        plot_data = PlotCreate(
            plot_number=plot_number,
            block=block,
            category="residential",
            status=status,
            amenities=amenities,
        )
        plot = await self.property_service.create_plot(plot_data)
        return plot, True

    async def _upsert_member(self, row: ConsolidatedPlotRow) -> tuple[Member, bool]:
        member_number = member_number_for_plot(row.plot_number)
        email = synthetic_member_email(row.plot_number)
        first_name, last_name = owner_name_parts(row.owner_name)

        existing = await self.member_repo.get_by_member_number(member_number)
        if existing:
            user_result = await self.db.execute(select(User).where(User.id == existing.id))
            user = user_result.scalar_one_or_none()
            if user:
                user.first_name = first_name
                user.last_name = last_name
            await self.member_repo.update(
                existing.id,
                MemberUpdate(status="active"),
            )
            return existing, False

        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                email=email,
                phone=None,
                password_hash=get_password_hash(secrets.token_urlsafe(16)),
                first_name=first_name,
                last_name=last_name,
                is_active=True,
                is_verified=False,
            )
            self.db.add(user)
            await self.db.flush()

        existing_member = await self.member_repo.get_by_user_id(user.id)
        if existing_member:
            await self.member_repo.update(
                existing_member.id,
                MemberUpdate(member_number=member_number, status="active"),
            )
            return existing_member, False

        member_data = MemberCreate(
            id=user.id,
            member_number=member_number,
            status="active",
            membership_start=self.as_of,
        )
        member = await self.member_repo.create(member_data)
        return member, True

    async def _ensure_ownership(self, plot_id: int, member_id: UUID) -> bool:
        owners = await self.property_service.get_plot_owners(plot_id)
        if any(o.member_id == member_id for o in owners):
            return False
        owner = PlotOwner(
            plot_id=plot_id,
            member_id=member_id,
            ownership_type="owner",
            share_percentage=100.0,
        )
        self.db.add(owner)
        await self.db.flush()
        return True

    async def _upsert_contribution(
        self,
        *,
        plot_id: int,
        member_id: UUID,
        reference: str,
        balance: Decimal,
    ) -> tuple[bool, bool]:
        result = await self.db.execute(
            select(Contribution).where(Contribution.reference_number == reference)
        )
        existing = result.scalar_one_or_none()

        if balance <= 0:
            if existing:
                await self.contribution_service.update(
                    existing.id,
                    ContributionUpdate(
                        amount_due=existing.amount_due,
                        amount_paid=existing.amount_due,
                        status="paid",
                    ),
                )
                return False, True
            return False, False

        amount_due = balance
        status = "overdue" if balance > 0 else "paid"
        if existing:
            await self.contribution_service.update(
                existing.id,
                ContributionUpdate(
                    due_date=self.as_of,
                    amount_due=amount_due,
                    amount_paid=Decimal("0"),
                    status=status,
                ),
            )
            return False, True

        contribution_data = ContributionCreate(
            member_id=member_id,
            plot_id=plot_id,
            due_date=self.as_of,
            amount_due=amount_due,
            amount_paid=Decimal("0"),
            status=status,
            reference_number=reference,
        )
        await self.contribution_service.create(contribution_data)
        return True, False


__all__ = ["EstateWorkbookImporter", "DEFAULT_AS_OF"]
