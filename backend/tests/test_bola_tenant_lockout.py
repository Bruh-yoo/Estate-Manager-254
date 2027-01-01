"""Regression: BOLA ownership, tenant isolation, lockout, WebAuthn.

BOLA test matrix for each protected resource:
  - Same tenant, owner access  -> ALLOWED
  - Cross-user (same tenant)   -> DENIED (403)
  - Missing authentication     -> 401
  - Invalid resource           -> 404

Fixtures establish the correct dependency chain:
    Estate -> User -> Member -> Payment / Contribution
    Estate -> Plot -> Contribution / MaintenanceRequest
"""

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import assert_owner_or_privileged, check_resource_ownership
from app.core.security import create_access_token, get_password_hash
from app.models.estate import Estate
from app.models.finance import Contribution, Payment
from app.models.maintenance import MaintenanceRequest
from app.models.member import Member
from app.models.property import Plot
from app.models.user import User


async def _make_estate(
    db: AsyncSession, name: str = "Test Estate", code: str | None = None
) -> Estate:
    """Create an estate (tenant boundary) for scoping."""
    if code is None:
        code = f"EST-{uuid.uuid4().hex[:8]}"
    estate = Estate(name=name, code=code)
    db.add(estate)
    await db.commit()
    await db.refresh(estate)
    return estate


async def _make_plot(
    db: AsyncSession, estate_id: int, plot_number: str | None = None, category: str = "residential"
) -> Plot:
    """Create a plot required by contribution/maintenance FK constraints."""
    if plot_number is None:
        plot_number = f"P-{uuid.uuid4().hex[:8]}"
    plot = Plot(plot_number=plot_number, category=category, status="occupied")
    db.add(plot)
    await db.commit()
    await db.refresh(plot)
    return plot


async def _make_user(
    db: AsyncSession, email: str, password: str = "testpassword123", estate_id=None
) -> User:
    from sqlalchemy import select

    from app.models.user import Role, UserRole

    user = User(
        email=email,
        password_hash=get_password_hash(password),
        first_name="Test",
        last_name="User",
        is_active=True,
        estate_id=estate_id,
    )
    db.add(user)
    await db.flush()

    # Assign 'member' role so DB-backed permission checks resolve correctly
    result = await db.execute(select(Role).where(Role.name == "member"))
    role = result.scalar_one_or_none()
    if role is None:
        role = Role(
            name="member",
            description="Regular member",
            is_system_role=True,
            permissions={
                "profile:view": True,
                "payments:read": True,
                "members:read": True,
                "properties:read": True,
                "contributions:read": True,
            },
        )
        db.add(role)
        await db.flush()
    user_role = UserRole(user_id=user.id, role_id=role.id)
    db.add(user_role)
    await db.commit()
    await db.refresh(user)
    return user


def _token_for(user: User, permissions: list) -> str:
    return create_access_token(
        subject=str(user.id),
        expires_delta=timedelta(hours=1),
        permissions=permissions,
        roles=["member"],
    )


async def _make_member(db: AsyncSession, user: User, estate_id, number: str) -> Member:
    member = Member(id=user.id, member_number=number, estate_id=estate_id, status="active")
    db.add(member)
    await db.commit()
    await db.refresh(member)
    return member


class TestEndpointBola:
    """BOLA tests for protected resources. Each test creates the full
    dependency chain so FK constraints are satisfied."""

    @pytest.mark.asyncio
    async def test_payment_cross_user_denied(self, client: AsyncClient, db: AsyncSession):
        """User B must not access User A's payment. Expect 403."""
        estate = await _make_estate(db, name="Payment Estate")
        owner = await _make_user(db, f"po_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        await _make_member(db, owner, estate.id, f"MB-{uuid.uuid4().hex[:6]}")
        other = await _make_user(db, f"px_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        pay = Payment(
            member_id=owner.id,
            amount=Decimal("100.00"),
            payment_date=date.today(),
            payment_method="cash",
            status="completed",
            estate_id=estate.id,
        )
        db.add(pay)
        await db.commit()
        await db.refresh(pay)
        headers = {"Authorization": f"Bearer {_token_for(other, ['payments:read'])}"}
        resp = await client.get(f"/api/v1/payments/{pay.id}", headers=headers)
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_payment_owner_allowed(self, client: AsyncClient, db: AsyncSession):
        """Payment owner can read their own payment. Expect 200."""
        estate = await _make_estate(db, name="Payment Owner Estate")
        owner = await _make_user(db, f"pwo_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        await _make_member(db, owner, estate.id, f"MB-{uuid.uuid4().hex[:6]}")
        pay = Payment(
            member_id=owner.id,
            amount=Decimal("250.00"),
            payment_date=date.today(),
            payment_method="cash",
            status="completed",
            estate_id=estate.id,
        )
        db.add(pay)
        await db.commit()
        await db.refresh(pay)
        headers = {"Authorization": f"Bearer {_token_for(owner, ['payments:read'])}"}
        resp = await client.get(f"/api/v1/payments/{pay.id}", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["member_id"] == str(owner.id)

    @pytest.mark.asyncio
    async def test_contribution_cross_user_denied(self, client: AsyncClient, db: AsyncSession):
        """User B must not access User A's contribution. Expect 403."""
        estate = await _make_estate(db, name="Contribution Estate")
        plot = await _make_plot(db, estate.id)
        owner = await _make_user(db, f"co_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        await _make_member(db, owner, estate.id, f"MB-{uuid.uuid4().hex[:6]}")
        other = await _make_user(db, f"cx_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        contrib = Contribution(
            member_id=owner.id,
            plot_id=plot.id,
            due_date=date.today() + timedelta(days=30),
            amount_due=Decimal("500.00"),
            status="pending",
            estate_id=estate.id,
        )
        db.add(contrib)
        await db.commit()
        await db.refresh(contrib)
        headers = {"Authorization": f"Bearer {_token_for(other, ['contributions:read'])}"}
        resp = await client.get(f"/api/v1/contributions/{contrib.id}", headers=headers)
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_contribution_owner_allowed(self, client: AsyncClient, db: AsyncSession):
        """Contribution owner can read their own contribution. Expect 200."""
        estate = await _make_estate(db, name="Contribution Owner Estate")
        plot = await _make_plot(db, estate.id)
        owner = await _make_user(db, f"cwo_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        await _make_member(db, owner, estate.id, f"MB-{uuid.uuid4().hex[:6]}")
        contrib = Contribution(
            member_id=owner.id,
            plot_id=plot.id,
            due_date=date.today() + timedelta(days=30),
            amount_due=Decimal("500.00"),
            status="pending",
            estate_id=estate.id,
        )
        db.add(contrib)
        await db.commit()
        await db.refresh(contrib)
        headers = {"Authorization": f"Bearer {_token_for(owner, ['contributions:read'])}"}
        resp = await client.get(f"/api/v1/contributions/{contrib.id}", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["member_id"] == str(owner.id)

    @pytest.mark.asyncio
    async def test_maintenance_cross_user_denied(self, client: AsyncClient, db: AsyncSession):
        """User B must not access User A's maintenance request. Expect 403."""
        estate = await _make_estate(db, name="Maintenance Estate")
        plot = await _make_plot(db, estate.id)
        owner = await _make_user(db, f"mo_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        await _make_member(db, owner, estate.id, f"MB-{uuid.uuid4().hex[:6]}")
        other = await _make_user(db, f"mx_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        row = MaintenanceRequest(
            plot_id=plot.id,
            title="CONFIDENTIAL_MAINTENANCE_REQUEST",
            issue_type="plumbing",
            description="Confidential maintenance request belonging to owner",
            priority="medium",
            status="open",
            member_id=owner.id,
            requested_by=owner.id,
            requested_at=datetime.utcnow(),
            estate_id=estate.id,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)
        headers = {"Authorization": f"Bearer {_token_for(other, [])}"}
        resp = await client.get(f"/api/v1/maintenance/requests/{row.id}", headers=headers)
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_maintenance_owner_allowed(self, client: AsyncClient, db: AsyncSession):
        """Maintenance request owner can read their own request. Expect 200."""
        estate = await _make_estate(db, name="Maintenance Owner Estate")
        plot = await _make_plot(db, estate.id)
        owner = await _make_user(db, f"mwo_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        await _make_member(db, owner, estate.id, f"MB-{uuid.uuid4().hex[:6]}")
        row = MaintenanceRequest(
            plot_id=plot.id,
            title="OWNER_MAINTENANCE_REQUEST",
            issue_type="electrical",
            description="Owner maintenance request",
            priority="high",
            status="open",
            member_id=owner.id,
            requested_by=owner.id,
            requested_at=datetime.utcnow(),
            estate_id=estate.id,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)
        headers = {"Authorization": f"Bearer {_token_for(owner, [])}"}
        resp = await client.get(f"/api/v1/maintenance/requests/{row.id}", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["title"] == "OWNER_MAINTENANCE_REQUEST"

    @pytest.mark.asyncio
    async def test_cross_tenant_payment_isolation(self, client: AsyncClient, db: AsyncSession):
        """Cross-tenant: User in Estate B must not retrieve Estate A's payment. Expect 403."""
        estate_a = await _make_estate(db, name="Estate Alpha", code=f"EA-{uuid.uuid4().hex[:6]}")
        estate_b = await _make_estate(db, name="Estate Beta", code=f"EB-{uuid.uuid4().hex[:6]}")

        owner_a = await _make_user(
            db, f"cta_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate_a.id
        )
        await _make_member(db, owner_a, estate_a.id, f"MA-{uuid.uuid4().hex[:6]}")

        user_b = await _make_user(
            db, f"ctb_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate_b.id
        )
        await _make_member(db, user_b, estate_b.id, f"MB-{uuid.uuid4().hex[:6]}")

        pay = Payment(
            member_id=owner_a.id,
            amount=Decimal("999.99"),
            payment_date=date.today(),
            payment_method="cash",
            status="completed",
            estate_id=estate_a.id,
        )
        db.add(pay)
        await db.commit()
        await db.refresh(pay)

        headers = {"Authorization": f"Bearer {_token_for(user_b, ['payments:read'])}"}
        resp = await client.get(f"/api/v1/payments/{pay.id}", headers=headers)
        assert resp.status_code == 403


class TestTenantIsolation:
    @pytest.mark.asyncio
    async def test_members_scoped_to_estate(self, client: AsyncClient, db: AsyncSession):
        estate_a = Estate(name="Estate A", code=f"EA-{uuid.uuid4().hex[:6]}")
        estate_b = Estate(name="Estate B", code=f"EB-{uuid.uuid4().hex[:6]}")
        db.add_all([estate_a, estate_b])
        await db.commit()
        await db.refresh(estate_a)
        await db.refresh(estate_b)

        user_a = await _make_user(
            db, f"ea_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate_a.id
        )
        user_b = await _make_user(
            db, f"eb_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate_b.id
        )
        await _make_member(db, user_a, estate_a.id, f"MA-{uuid.uuid4().hex[:6]}")
        await _make_member(db, user_b, estate_b.id, f"MB-{uuid.uuid4().hex[:6]}")

        headers = {"Authorization": f"Bearer {_token_for(user_a, ['members:read'])}"}
        resp = await client.get("/api/v1/members", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body, list)
        assert not any(m.get("estate_id") == estate_b.id for m in body)
        assert any(m.get("estate_id") == estate_a.id for m in body)


class TestAccountLockout:
    @pytest.mark.asyncio
    async def test_five_failures_lock_account(self, client: AsyncClient, db: AsyncSession):
        email = f"lock_{uuid.uuid4().hex[:8]}@example.com"
        await _make_user(db, email, password="Correct$123")
        for _i in range(4):
            resp = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "Wrong$123"}
            )
            assert resp.status_code == 401
        resp = await client.post(
            "/api/v1/auth/login", json={"email": email, "password": "Wrong$123"}
        )
        assert resp.status_code == 423
        resp = await client.post(
            "/api/v1/auth/login", json={"email": email, "password": "Correct$123"}
        )
        assert resp.status_code == 423


class TestWebAuthnAttestation:
    def test_registration_uses_none_attestation(self):
        from app.services.webauthn import WebAuthnService

        options = WebAuthnService.get_registration_options(
            user_id="user-123", user_email="u@example.com", user_name="U"
        )
        assert options["attestation"] == "none"


class TestCheckResourceOwnership:
    @pytest.mark.asyncio
    async def test_owner_allowed_other_denied(self, db: AsyncSession):
        # Create full dependency chain: Estate -> Plot, Estate -> User -> Member
        estate = await _make_estate(db, name="Ownership Estate")
        plot = await _make_plot(db, estate.id)
        owner = await _make_user(db, f"o_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        await _make_member(db, owner, estate.id, f"MB-{uuid.uuid4().hex[:6]}")
        other = await _make_user(db, f"x_{uuid.uuid4().hex[:8]}@example.com", estate_id=estate.id)
        row = MaintenanceRequest(
            plot_id=plot.id,
            title="t",
            issue_type="plumbing",
            description="d",
            priority="medium",
            status="open",
            member_id=owner.id,
            requested_by=owner.id,
            requested_at=datetime.utcnow(),
            estate_id=estate.id,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        got = await check_resource_ownership(row.id, user=owner, db=db, model=MaintenanceRequest)
        assert got.id == row.id

        with pytest.raises(Exception) as exc:
            await check_resource_ownership(row.id, user=other, db=db, model=MaintenanceRequest)
        assert getattr(exc.value, "status_code", None) == 403

        with pytest.raises(Exception) as exc2:
            await check_resource_ownership(999999, user=owner, db=db, model=MaintenanceRequest)
        assert getattr(exc2.value, "status_code", None) == 404

        with pytest.raises(Exception) as exc3:
            await check_resource_ownership(row.id, user=owner, db=db, model=None)
        assert getattr(exc3.value, "status_code", None) == 500

    @pytest.mark.asyncio
    async def test_assert_owner_or_privileged(self, db: AsyncSession):
        owner = await _make_user(db, f"a_{uuid.uuid4().hex[:8]}@example.com")
        other = await _make_user(db, f"b_{uuid.uuid4().hex[:8]}@example.com")
        assert_owner_or_privileged(owner, [owner.id])
        with pytest.raises(Exception) as exc:
            assert_owner_or_privileged(other, [owner.id])
        assert getattr(exc.value, "status_code", None) == 403
