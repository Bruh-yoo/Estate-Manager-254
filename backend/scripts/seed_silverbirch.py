#!/usr/bin/env python3
"""
Provision SilverBirch Estate tenant, branding, finance settings, and role users.

Usage (from backend/ with DATABASE_URL and SEED_DEFAULT_PASSWORD set):
  SEED_DEFAULT_PASSWORD="<strong-one-time-password>" python3 scripts/seed_silverbirch.py

The script refuses to run without SEED_DEFAULT_PASSWORD. The value is used only
for newly created accounts and is never printed; existing account passwords are
not changed.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

import bcrypt
from sqlalchemy import select


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
from app.db.session import _get_session_factory
from app.models.estate import Estate
from app.models.user import Role, User, UserRole

ESTATE_CODE = "SILVERBIRCH"


def require_configured_password() -> str:
    """Require an operator-supplied password without echoing it."""
    password = (os.environ.get("SEED_DEFAULT_PASSWORD") or "").strip()
    if not password:
        raise RuntimeError("SEED_DEFAULT_PASSWORD must be set before running the seed")
    return password

SILVERBIRCH_BRANDING = {
    "logo_url": "/estates/silverbirch/logo-primary.jpg",
    "logo_compact_url": "/estates/silverbirch/logo-primary.jpg",
    "display_name": "SilverBirch Estate",
    "tagline": "Nairobi, Kenya",
    "colors": {
        "primary_teal": "#004866",
        "primary_teal_hover": "#00384F",
        "leaf_green": "#66CB23",
        "leaf_green_hover": "#55AE1C",
        "slate_gray": "#808A96",
        "text_main": "#172B35",
        "text_muted": "#657580",
        "background_soft": "#F4F7F8",
        "card": "#FFFFFF",
        "border": "#D9E1E5",
        "success": "#218739",
        "warning": "#9A6700",
        "error": "#B42318",
    },
}

# Phase 1 rules from SilverBirch requirements PDF (pending board sign-off for disputed items).
SILVERBIRCH_SETTINGS = {
    "finance": {
        "development_contribution_principal_kes": 160_000,
        "development_penalty_cap_kes": 48_000,
        "development_tranche_max_with_penalty_kes": 208_000,
        "resident_service_charge_monthly_kes": 2_500,
        "non_resident_service_charge_monthly_kes": 1_000,
        "service_charge_invoice_day": 1,
        "payment_reference_patterns": ["PLOT-{plot}-SERVICE", "PLOT-{plot}-DEV"],
        "active_resident_requires_both_development_tranches": True,
    },
    "roles": {
        "administrator": "Estate Manager operational overview",
        "accounting": "Finance import, reconciliation, reports",
        "board": "Read-only strategic reporting",
        "resident": "Invoices, payments, visitors",
        "non_resident": "Service charge only",
        "security": "Gate and visitor operations",
    },
}

SEED_USERS = [
    ("admin@silverbirch.estate", "Estate", "Manager", "admin"),
    ("finance@silverbirch.estate", "Finance", "Officer", "finance"),
    ("board@silverbirch.estate", "Board", "Member", "board"),
    ("security@silverbirch.estate", "Gate", "Officer", "security"),
    ("resident@silverbirch.estate", "Sample", "Resident", "member"),
]


async def main() -> None:
    configured_password = require_configured_password()
    session_factory = _get_session_factory()
    async with session_factory() as db:
        result = await db.execute(select(Estate).where(Estate.code == ESTATE_CODE))
        estate = result.scalar_one_or_none()
        if not estate:
            estate = Estate(
                code=ESTATE_CODE,
                name="SilverBirch Estate",
                description="SilverBirch gated community — Phase 1 tenant",
                logo_url=SILVERBIRCH_BRANDING["logo_url"],
                branding=SILVERBIRCH_BRANDING,
                settings=SILVERBIRCH_SETTINGS,
                is_active=True,
            )
            db.add(estate)
            await db.flush()
            print(f"Created estate {ESTATE_CODE} (id={estate.id})")
        else:
            estate.name = "SilverBirch Estate"
            estate.logo_url = SILVERBIRCH_BRANDING["logo_url"]
            estate.branding = SILVERBIRCH_BRANDING
            estate.settings = SILVERBIRCH_SETTINGS
            estate.is_active = True
            print(f"Updated estate {ESTATE_CODE} (id={estate.id})")

        roles_result = await db.execute(select(Role))
        roles_by_name = {r.name: r for r in roles_result.scalars().all()}

        for email, first, last, role_name in SEED_USERS:
            role = roles_by_name.get(role_name)
            if not role:
                print(f"SKIP {email}: role {role_name} not found — run migrations/seed first")
                continue

            user_result = await db.execute(select(User).where(User.email == email))
            user = user_result.scalar_one_or_none()
            if not user:
                user = User(
                    email=email,
                    password_hash=_hash_password(configured_password),
                    first_name=first,
                    last_name=last,
                    is_active=True,
                    is_verified=True,
                    estate_id=estate.id,
                    must_change_password=True,
                    default_password_prompts=0,
                )
                db.add(user)
                await db.flush()
                print(f"Created user {email}")
            else:
                user.estate_id = estate.id
                user.is_active = True
                user.is_verified = True
                print(f"Updated user {email}")

            link = await db.execute(
                select(UserRole).where(
                    UserRole.user_id == user.id,
                    UserRole.role_id == role.id,
                )
            )
            if not link.scalar_one_or_none():
                db.add(UserRole(user_id=user.id, role_id=role.id))
                print(f"  Assigned role {role_name}")

        await db.commit()
        print("\nSilverBirch seed complete.")
        print(f"  Estate code: {ESTATE_CODE}")
        print("  Credential mode: operator-supplied password for new users; plaintext omitted")
        print("  Users:", ", ".join(u[0] for u in SEED_USERS))


if __name__ == "__main__":
    asyncio.run(main())
