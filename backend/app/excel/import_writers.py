"""
Persist mapped tabular import rows to the database.
"""

from __future__ import annotations

import secrets
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.models.member import Member
from app.models.user import User
from app.repositories.member import MemberRepository
from app.schemas.finance import ContributionCreate
from app.schemas.member import MemberCreate
from app.schemas.property import PlotCreate
from app.services.contribution import ContributionService
from app.services.property import PropertyService


def _clean(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return value


def _parse_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _parse_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    if value is None or str(value).strip() == "":
        return default
    try:
        return Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError):
        return default


class TabularImportWriter:
    """Write validated import rows into domain tables."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.property_service = PropertyService(db)
        self.contribution_service = ContributionService(db)
        self.member_repo = MemberRepository(db)

    async def persist_row(self, target_table: str, data: dict[str, Any]) -> tuple[bool, str | None]:
        table = (target_table or "").lower()
        if table == "members":
            return await self._persist_member(data)
        if table in {"properties", "plots"}:
            return await self._persist_property(data)
        if table == "contributions":
            return await self._persist_contribution(data)
        return False, f"Unsupported target table: {target_table}"

    async def _persist_member(self, data: dict[str, Any]) -> tuple[bool, str | None]:
        email = _clean(data.get("email"))
        member_number = _clean(data.get("member_number"))
        first_name = _clean(data.get("first_name")) or "Imported"
        last_name = _clean(data.get("last_name")) or "Member"

        if not email:
            return False, "Email is required for member import"
        if not member_number:
            return False, "Member number is required"

        existing_number = await self.member_repo.get_by_member_number(member_number)
        if existing_number:
            return False, f"Member number already exists: {member_number}"

        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user is None:
            user = User(
                email=email,
                phone=_clean(data.get("phone")),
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
            return False, f"Member already exists for email: {email}"

        membership_start = _parse_date(data.get("membership_start"))
        member_data = MemberCreate(
            id=user.id,
            member_number=member_number,
            id_number=_clean(data.get("id_number")),
            kra_pin=_clean(data.get("kra_pin")),
            status=_clean(data.get("status")) or "active",
            membership_start=membership_start,
        )
        await self.member_repo.create(member_data)
        return True, None

    async def _persist_property(self, data: dict[str, Any]) -> tuple[bool, str | None]:
        plot_number = _clean(data.get("plot_number"))
        category = _clean(data.get("category")) or "residential"

        if not plot_number:
            return False, "Plot number is required"

        existing = await self.property_service.get_plot_by_number(plot_number)
        if existing:
            return False, f"Plot already exists: {plot_number}"

        size_sq_m = data.get("size_sq_m")
        parsed_size = float(size_sq_m) if size_sq_m not in (None, "") else None

        plot_data = PlotCreate(
            plot_number=plot_number,
            block=_clean(data.get("block")),
            size_sq_m=parsed_size,
            category=category,
            type=_clean(data.get("type")),
            status=_clean(data.get("status")) or "available",
            amenities=[a.strip() for a in str(data.get("amenities") or "").split(",") if a.strip()] or None,
        )
        await self.property_service.create_plot(plot_data)
        return True, None

    async def _persist_contribution(self, data: dict[str, Any]) -> tuple[bool, str | None]:
        member_ref = _clean(data.get("member_id"))
        plot_ref = data.get("plot_id")
        due_date = _parse_date(data.get("due_date"))
        amount_due = _parse_decimal(data.get("amount_due"))

        if not member_ref:
            return False, "Member ID is required"
        if plot_ref in (None, ""):
            return False, "Plot ID is required"
        if due_date is None:
            return False, "Due date is required"
        if amount_due <= 0:
            return False, "Amount due must be greater than zero"

        try:
            member_id = UUID(str(member_ref))
        except ValueError:
            member = await self.member_repo.get_by_member_number(str(member_ref))
            if not member:
                return False, f"Member not found: {member_ref}"
            member_id = member.id

        try:
            plot_id = int(plot_ref)
        except (TypeError, ValueError):
            plot = await self.property_service.get_plot_by_number(str(plot_ref))
            if not plot:
                return False, f"Plot not found: {plot_ref}"
            plot_id = plot.id

        contribution_data = ContributionCreate(
            member_id=member_id,
            plot_id=plot_id,
            due_date=due_date,
            amount_due=amount_due,
            amount_paid=_parse_decimal(data.get("amount_paid")),
            status=_clean(data.get("status")) or "pending",
            reference_number=_clean(data.get("reference_number")),
        )
        await self.contribution_service.create(contribution_data)
        return True, None


__all__ = ["TabularImportWriter"]
