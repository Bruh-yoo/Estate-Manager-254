"""Unit tests for temporary / default password change policy."""

from app.core.default_passwords import (
    DEFAULT_PASSWORD_PROMPT_LIMIT,
    clear_must_change_password,
    is_default_password,
    mark_must_change_if_default,
    path_allowed_during_forced_change,
    password_change_status,
    record_password_change_prompt,
)


class _FakeUser:
    def __init__(self) -> None:
        self.must_change_password = False
        self.default_password_prompts = 0
        self.password_hash = "x"


def test_known_defaults_detected() -> None:
    assert is_default_password("SilverBirch2026!")
    assert is_default_password("Silverbirch2026!")
    assert not is_default_password("MySecurePass!99")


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
