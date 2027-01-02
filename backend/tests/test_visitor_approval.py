import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.models.visitor import VisitorRegistration


async def _create_pending_visitor(db: AsyncSession, user_id) -> int:
    member_result = await db.execute(select(Member).where(Member.id == user_id))
    member = member_result.scalar_one_or_none()
    if member is None:
        member = Member(id=user_id, member_number=f"VIS-{str(user_id)[:8]}")
        db.add(member)
        await db.flush()

    registration = VisitorRegistration(
        visitor_name="Approval Test Visitor",
        purpose="Testing approval workflow",
        host_member_id=user_id,
        registered_by=user_id,
        expected_check_in=datetime.now(UTC) + timedelta(days=1),
        registered_at=datetime.now(UTC),
        status="pending",
        estate_id=None,
    )
    db.add(registration)
    await db.commit()
    await db.refresh(registration)
    return registration.id


@pytest.mark.asyncio
async def test_admin_can_list_and_approve_pending_visitor(
    client: AsyncClient,
    admin_token: str,
    test_user: dict,
    db: AsyncSession,
):
    registration_id = await _create_pending_visitor(db, test_user["id"])
    headers = {"Authorization": f"Bearer {admin_token}"}

    listed = await client.get("/api/v1/visitor/pending", headers=headers)
    assert listed.status_code == 200
    assert registration_id in {row["id"] for row in listed.json()}
    assert all("visitor_id_number" not in row for row in listed.json())

    approved = await client.post(
        f"/api/v1/visitor/{registration_id}/approve", headers=headers
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert "visitor_id_number" not in approved.json()

    repeated = await client.post(
        f"/api/v1/visitor/{registration_id}/approve", headers=headers
    )
    assert repeated.status_code == 409


@pytest.mark.asyncio
async def test_non_admin_cannot_review_pending_visitors(
    client: AsyncClient,
    test_token: str,
    test_user: dict,
    db: AsyncSession,
):
    registration_id = await _create_pending_visitor(db, test_user["id"])
    headers = {"Authorization": f"Bearer {test_token}"}

    listed = await client.get("/api/v1/visitor/pending", headers=headers)
    assert listed.status_code == 403

    decision = await client.post(
        f"/api/v1/visitor/{registration_id}/approve", headers=headers
    )
    assert decision.status_code == 403


@pytest.mark.asyncio
async def test_visitor_decision_returns_404_for_missing_registration(
    client: AsyncClient, admin_token: str
):
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.post("/api/v1/visitor/999999999/approve", headers=headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_concurrent_visitor_decisions_allow_only_one_transition(
    client: AsyncClient,
    admin_token: str,
    test_user: dict,
    db: AsyncSession,
):
    registration_id = await _create_pending_visitor(db, test_user["id"])
    headers = {"Authorization": f"Bearer {admin_token}"}

    approve, reject = await asyncio.gather(
        client.post(f"/api/v1/visitor/{registration_id}/approve", headers=headers),
        client.post(f"/api/v1/visitor/{registration_id}/reject", headers=headers),
    )

    assert sorted([approve.status_code, reject.status_code]) == [200, 409]
