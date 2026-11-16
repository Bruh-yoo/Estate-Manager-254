"""Detect SilverBirch / Excel default passwords and force-reset policy."""

from __future__ import annotations

import os
from typing import Any, Optional

from app.models.user import User

# After this many successful logins still on a default password, change is mandatory (non-dismissible).
DEFAULT_PASSWORD_PROMPT_LIMIT = 3

# Paths still allowed when password_change_required (prompts >= limit).
PASSWORD_CHANGE_ALLOWED_SUFFIXES = (
    "/auth/change-password",
    "/auth/logout",
    "/auth/session",
    "/auth/refresh",
)


def known_default_passwords() -> set[str]:
    """Configured temporary passwords used by seed / Excel provision."""
    return {
        os.environ.get("SEED_DEFAULT_PASSWORD", "SilverBirch2026!"),
        os.environ.get("EXCEL_MEMBER_DEFAULT_PASSWORD", "Silverbirch2026!"),
    }


def is_default_password(plain: str) -> bool:
    return bool(plain) and plain in known_default_passwords()


def mark_must_change_if_default(user: User, plain_password: Optional[str]) -> None:
    """Set must_change_password when the typed password is a known default."""
    if plain_password is not None and is_default_password(plain_password):
        user.must_change_password = True


def record_password_change_prompt(user: User) -> dict[str, Any]:
    """
    Increment prompt count on a completed login while must_change_password is set.

    Returns payload fields for login/session responses.
    """
    if getattr(user, "must_change_password", False):
        current = int(getattr(user, "default_password_prompts", 0) or 0)
        user.default_password_prompts = min(current + 1, DEFAULT_PASSWORD_PROMPT_LIMIT)

    prompts = int(getattr(user, "default_password_prompts", 0) or 0)
    must = bool(getattr(user, "must_change_password", False))
    return {
        "must_change_password": must,
        "password_change_prompt": prompts if must else 0,
        "password_change_prompt_max": DEFAULT_PASSWORD_PROMPT_LIMIT,
        "password_change_required": must and prompts >= DEFAULT_PASSWORD_PROMPT_LIMIT,
    }


def password_change_status(user: User) -> dict[str, Any]:
    """Status without incrementing (session / after change)."""
    prompts = int(getattr(user, "default_password_prompts", 0) or 0)
    must = bool(getattr(user, "must_change_password", False))
    return {
        "must_change_password": must,
        "password_change_prompt": prompts if must else 0,
        "password_change_prompt_max": DEFAULT_PASSWORD_PROMPT_LIMIT,
        "password_change_required": must and prompts >= DEFAULT_PASSWORD_PROMPT_LIMIT,
    }


def clear_must_change_password(user: User) -> None:
    user.must_change_password = False
    user.default_password_prompts = 0


def path_allowed_during_forced_change(path: str) -> bool:
    normalized = (path or "").rstrip("/") or "/"
    return any(normalized.endswith(suffix) for suffix in PASSWORD_CHANGE_ALLOWED_SUFFIXES)
