"""Unit and endpoint tests for temporary / default password change policy."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.default_passwords import (
    DEFAULT_PASSWORD_PROMPT_LIMIT,
    clear_must_change_password,
    generate_temporary_password,
    is_default_password,
    mark_must_change_if_default,
    password_change_status,
    path_allowed_during_forced_change,
    record_password_change_prompt,
)
from app.core.security import create_access_token, get_password_hash
from app.models.user import Role, User, UserRole


class _FakeUser:
    def __init__(self) -> None:
        self.must_change_password = False
        self.default_password_prompts = 0
        self.password_hash = "x"


def test_known_defaults_detected() -> None:
    assert is_default_password("SilverBirch2026!")
    assert is_default_password("Silverbirch2026!")
    assert not is_default_password("MySecurePass!99")
    generated = generate_temporary_password()
    assert len(generated) >= 20
    assert not is_default_password(generated)


def test_prompt_increments_to_three_then_required() -> None:
    user = _FakeUser()
    mark_must_change_if_default(user, "Silverbirch2026!")
    assert user.must_change_password is True

    for n in range(1, DEFAULT_PASSWORD_PROMPT_LIMIT + 1):
        flags = record_password_change_prompt(user)
        assert flags["password_change_prompt"] == n
        assert flags["must_change_password"] is True
        assert flags["password_change_required"] is (n >= DEFAULT_PASSWORD_PROMPT_LIMIT)

    # Further logins stay capped at the limit
    flags = record_password_change_prompt(user)
    assert flags["password_change_prompt"] == DEFAULT_PASSWORD_PROMPT_LIMIT
    assert flags["password_change_required"] is True


def test_clear_and_allowed_paths() -> None:
    user = _FakeUser()
    user.must_change_password = True
    user.default_password_prompts = 3
    clear_must_change_password(user)
    assert password_change_status(user)["must_change_password"] is False
    assert path_allowed_during_forced_change("/api/v1/auth/change-password")
    assert path_allowed_during_forced_change("/api/v1/auth/logout")
    assert not path_allowed_during_forced_change("/api/v1/members")


@pytest.mark.asyncio
async def test_server_enforces_must_change_password_after_prompt_limit(
    client: AsyncClient,
    db: AsyncSession,
) -> None:
    """Server blocks protected API routes (403) once default_password_prompts hits limit."""
    res = await db.execute(select(Role).where(Role.name == "member"))
    role = res.scalar_one_or_none()
    if role is None:
        role = Role(name="member", description="Member", is_system_role=True, permissions={})
        db.add(role)
        await db.flush()

    user = User(
        email=f"force_pw_{uuid.uuid4().hex[:8]}@example.com",
        password_hash=get_password_hash("TemporaryPassphrase#2026"),
        first_name="Temp",
        last_name="Member",
        is_active=True,
        must_change_password=True,
        default_password_prompts=DEFAULT_PASSWORD_PROMPT_LIMIT,
    )
    db.add(user)
    await db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    await db.commit()
    await db.refresh(user)

    token = create_access_token(subject=str(user.id), roles=["member"])
    headers = {"Authorization": f"Bearer {token}"}

    blocked = await client.get("/api/v1/members", headers=headers)
    assert blocked.status_code == 403
    assert "password change required" in blocked.json()["message"].lower()

    session_res = await client.get("/api/v1/auth/session", headers=headers)
    assert session_res.status_code == 200
