"""
Load consolidated estate workbook rows into domain tables (upsert + audit-friendly).
"""

from __future__ import annotations

import os
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.default_passwords import generate_temporary_password
from app.core.security import get_password_hash
from app.excel.estate_workbook import (
    ConsolidatedPlotRow,
    EstateWorkbookParseResult,
    member_address_for_row,
    member_number_for_plot,
    occupancy_type_for_row,
    owner_name_parts,
    parse_estate_workbook,
    plot_coordinates_payload,
    plot_status_for_occupancy,
    synthetic_member_email,
    zone_code_from_excel,
)
from app.models.finance import Contribution
from app.models.member import Member
from app.models.property import PlotOwner, Zone
from app.models.user import Role, User, UserRole
from app.repositories.member import MemberRepository
from app.schemas.finance import ContributionCreate, ContributionUpdate
from app.schemas.member import MemberCreate, MemberUpdate
from app.schemas.property import PlotCreate, PlotUpdate
from app.services.contribution import ContributionService
from app.services.property import PropertyService

DEFAULT_AS_OF = date(2022, 6, 30)
EXCEL_MEMBER_ROLE = "member"


def _resolve_member_temp_password() -> str:
    """Use operator-configured env temp password or generate a random one-time password."""
    configured = (os.environ.get("EXCEL_MEMBER_DEFAULT_PASSWORD") or "").strip()
    return configured or generate_temporary_password()

CONTRIBUTION_SPECS = (
    ("EXCEL-OLD160K", "old_160k_balance"),
    ("EXCEL-SVC", "service_charge_balance"),
    ("EXCEL-NEW160K", "new_160k_balance"),
)


class EstateWorkbookImporter:
    """Upsert plots, members, and contribution balances from consolidated Excel."""

    def __init__(
        self,
        db: AsyncSession,
        as_of: date = DEFAULT_AS_OF,
        *,
        estate_id: int | None = None,
        estate_code: str | None = None,
    ):
        self.db = db
        self.as_of = as_of
        self.estate_id = estate_id
        self.estate_code = (estate_code or "").upper() or None
        self.property_service = PropertyService(db)
        self.contribution_service = ContributionService(db)
        self.member_repo = MemberRepository(db)
        self._zone_ids: dict[str, int] = {}
        self._member_role_id: int | None = None

    async def _ensure_member_role(self, user: User) -> None:
        """Assign the resident `member` role so Excel owners can sign in to the portal."""
        if self._member_role_id is None:
            result = await self.db.execute(select(Role).where(Role.name == EXCEL_MEMBER_ROLE))
            role = result.scalar_one_or_none()
            if not role:
                return
            self._member_role_id = role.id
        existing = await self.db.execute(
            select(UserRole).where(
                UserRole.user_id == user.id,
                UserRole.role_id == self._member_role_id,
            )
        )
        if existing.scalar_one_or_none():
            return
        self.db.add(UserRole(user_id=user.id, role_id=self._member_role_id))

    async def import_file(self, file_path: str) -> dict[str, Any]:
        parsed = parse_estate_workbook(file_path)
        return await self.import_parsed(parsed)

    async def import_parsed(self, parsed: EstateWorkbookParseResult) -> dict[str, Any]:
        stats: dict[str, Any] = {
            "plots_created": 0,
            "plots_updated": 0,
            "members_created": 0,
            "members_updated": 0,
            "contributions_created": 0,
            "contributions_updated": 0,
            "ownerships_linked": 0,
            "vacant_plots": 0,
            "resident_plots": 0,
            "non_resident_plots": 0,
            "rows_processed": 0,
            "errors": list(parsed.parse_errors),
        }

        for row in parsed.rows:
            try:
                async with self.db.begin_nested():
                    await self._import_row(row, stats)
                stats["rows_processed"] += 1
            except Exception as exc:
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
        occupancy = occupancy_type_for_row(row)
        if occupancy == "resident":
            stats["resident_plots"] += 1
        elif occupancy == "vacant":
            stats["vacant_plots"] += 1
        else:
            stats["non_resident_plots"] += 1

        plot, plot_created = await self._upsert_plot(row, occupancy)
        if plot_created:
            stats["plots_created"] += 1
        else:
            stats["plots_updated"] += 1

        if occupancy == "vacant":
            await self._clear_plot_ownership(plot.id)
            await self._deactivate_placeholder_member(row.plot_number)
            return

        member, member_created = await self._upsert_member(row, occupancy)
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

    async def _resolve_zone_id(self, row: ConsolidatedPlotRow) -> int | None:
        code = zone_code_from_excel(row.zone)
        if not code:
            return None
        if code in self._zone_ids:
            return self._zone_ids[code]
        result = await self.db.execute(select(Zone).where(Zone.code == code))
        zone = result.scalar_one_or_none()
        if zone is None:
            label = f"Zone {row.zone}" if row.zone else code
            zone = Zone(name=label, code=code, description=f"SilverBirch {label}")
            self.db.add(zone)
            await self.db.flush()
        self._zone_ids[code] = zone.id
        return zone.id

    async def _clear_plot_ownership(self, plot_id: int) -> None:
        await self.db.execute(delete(PlotOwner).where(PlotOwner.plot_id == plot_id))
        await self.db.flush()

    async def _deactivate_placeholder_member(self, plot_number: str) -> None:
        """Unsold inventory rows should not appear as active members."""
        member_number = member_number_for_plot(plot_number)
        existing = await self.member_repo.get_by_member_number(member_number)
        if not existing:
            return
        await self.member_repo.update(
            existing.id,
            MemberUpdate.model_validate({"status": "inactive"}),
            commit=False,
        )

    async def _upsert_plot(
        self, row: ConsolidatedPlotRow, occupancy: str
    ) -> tuple[Any, bool]:
        plot_number = row.plot_number
        block = f"Zone-{row.zone}" if row.zone else "General"
        status = plot_status_for_occupancy(occupancy)  # type: ignore[arg-type]
        amenities = None
        if row.remark:
            amenities = [row.remark]
        zone_id = await self._resolve_zone_id(row)
        coordinates = plot_coordinates_payload(row, occupancy)  # type: ignore[arg-type]

        existing = await self.property_service.get_plot_by_number(
            plot_number, load_relationships=False
        )
        if existing:
            update = PlotUpdate.model_validate(
                {
                    "block": block,
                    "category": "residential",
                    "status": status,
                    "zone_id": zone_id,
                    "coordinates": coordinates,
                    "amenities": amenities,
                }
            )
            await self.property_service.update_plot(existing.id, update, commit=False)
            existing.status = status
            existing.zone_id = zone_id
            existing.coordinates = coordinates
            return existing, False

        plot_data = PlotCreate.model_validate(
            {
                "plot_number": plot_number,
                "block": block,
                "category": "residential",
                "status": status,
                "zone_id": zone_id,
                "coordinates": coordinates,
                "amenities": amenities,
            }
        )
        plot = await self.property_service.create_plot(plot_data, commit=False)
        return plot, True

    async def _upsert_member(
        self, row: ConsolidatedPlotRow, occupancy: str
    ) -> tuple[Member, bool]:
        member_number = member_number_for_plot(row.plot_number)
        email = synthetic_member_email(row.plot_number, estate_code=self.estate_code)
        first_name, last_name = owner_name_parts(row.owner_name)
        excel_meta = {
            "zone": row.zone,
            "resident_flag": (row.resident or "").strip().upper() or None,
            "occupancy_type": occupancy,
            "plots_count": row.plots_count,
            "total_amount_owing": str(row.total_amount_owing),
            "source_row": row.source_row,
        }
        address = member_address_for_row(row)

        member_status = "inactive" if occupancy == "vacant" else "active"

        existing = await self.member_repo.get_by_member_number(member_number)
        if existing:
            user_result = await self.db.execute(select(User).where(User.id == existing.id))
            user = user_result.scalar_one_or_none()
            if user:
                user.first_name = first_name
                user.last_name = last_name
                user.password_hash = get_password_hash(_resolve_member_temp_password())
                user.must_change_password = True
                user.default_password_prompts = 0
                user.is_active = member_status == "active"
                if self.estate_id:
                    user.estate_id = self.estate_id
                await self._ensure_member_role(user)
            await self.member_repo.update(
                existing.id,
                MemberUpdate.model_validate(
                    {
                        "status": member_status,
                        "estate_id": self.estate_id,
                        "address": address,
                        "emergency_contact": {"excel_workbook": excel_meta},
                    }
                ),
                commit=False,
            )
            return existing, False

        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                email=email,
                phone=None,
                password_hash=get_password_hash(_resolve_member_temp_password()),
                first_name=first_name,
                last_name=last_name,
                is_active=member_status == "active",
                is_verified=False,
                estate_id=self.estate_id,
                must_change_password=True,
                default_password_prompts=0,
            )
            self.db.add(user)
            await self.db.flush()
            await self._ensure_member_role(user)
        else:
            user.password_hash = get_password_hash(_resolve_member_temp_password())
            user.must_change_password = True
            user.default_password_prompts = 0
            user.first_name = first_name
            user.last_name = last_name
            user.is_active = member_status == "active"
            if self.estate_id:
                user.estate_id = self.estate_id
            await self._ensure_member_role(user)

        existing_member = await self.member_repo.get_by_user_id(user.id)
        if existing_member:
            await self.member_repo.update(
                existing_member.id,
                MemberUpdate.model_validate(
                    {
                        "member_number": member_number,
                        "status": member_status,
                        "estate_id": self.estate_id,
                    }
                ),
                commit=False,
            )
            return existing_member, False

        member_data = MemberCreate.model_validate(
            {
                "id": user.id,
                "member_number": member_number,
                "status": member_status,
                "membership_start": self.as_of,
                "estate_id": self.estate_id,
                "address": address,
                "emergency_contact": {"excel_workbook": excel_meta},
            }
        )
        member = await self.member_repo.create(member_data, commit=False)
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
                due = Decimal(str(existing.amount_due))
                await self.contribution_service.update(
                    existing.id,
                    ContributionUpdate.model_validate(
                        {
                            "amount_due": due,
                            "amount_paid": due,
                            "status": "paid",
                        }
                    ),
                    commit=False,
                )
                return False, True
            return False, False

        amount_due = balance
        status = "overdue" if balance > 0 else "paid"
        if existing:
            if self.estate_id and not existing.estate_id:
                existing.estate_id = self.estate_id
            await self.contribution_service.update(
                existing.id,
                ContributionUpdate.model_validate(
                    {
                        "due_date": self.as_of,
                        "amount_due": amount_due,
                        "amount_paid": Decimal("0"),
                        "status": status,
                    }
                ),
                commit=False,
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
            estate_id=self.estate_id,
        )
        await self.contribution_service.create(contribution_data, commit=False)
        return True, False


__all__ = ["DEFAULT_AS_OF", "EstateWorkbookImporter"]
