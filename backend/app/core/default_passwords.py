"""Detect legacy/configured temporary passwords and enforce forced password rotation."""

from __future__ import annotations

import hashlib
import os
import secrets
from typing import Any

from app.models.user import User

# After this many successful logins still on a temporary password, change is mandatory.
DEFAULT_PASSWORD_PROMPT_LIMIT = 3

# Paths still allowed when password_change_required (prompts >= limit).
PASSWORD_CHANGE_ALLOWED_SUFFIXES = (
    "/auth/change-password",
    "/auth/logout",
    "/auth/session",
    "/auth/refresh",
)

# SHA-256 digests of historical seeded defaults kept only so any existing accounts
# still using them are detected and forced to rotate on next login.
_LEGACY_DEFAULT_PASSWORD_SHA256: frozenset[str] = frozenset(
    {
        "dda530ff289f7c3a0292b09cf5a957f529cad903285348a4fe6be550e40bd836",
        "82a3f2db2300a9059852f665a27c4bcfbba364470cc79de825556d6b1f81449d",
    }
)


def generate_temporary_password() -> str:
    """Return a high-entropy random one-time password for provisioning."""
    return secrets.token_urlsafe(18)


def known_default_passwords() -> set[str]:
    """Return operator-supplied temporary passwords from environment variables."""
    candidates: set[str] = set()
    for var in ("SEED_DEFAULT_PASSWORD", "EXCEL_MEMBER_DEFAULT_PASSWORD"):
        val = (os.environ.get(var) or "").strip()
        if val:
            candidates.add(val)
    extra = os.environ.get("KNOWN_DEFAULT_PASSWORDS") or ""
    for part in extra.split(","):
        cleaned = part.strip()
        if cleaned:
            candidates.add(cleaned)
    return candidates


def is_default_password(plain: str) -> bool:
    if not plain:
        return False
    if plain in known_default_passwords():
        return True
    digest = hashlib.sha256(plain.encode("utf-8")).hexdigest()
    return digest in _LEGACY_DEFAULT_PASSWORD_SHA256


def mark_must_change_if_default(user: User, plain_password: str | None) -> None:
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
