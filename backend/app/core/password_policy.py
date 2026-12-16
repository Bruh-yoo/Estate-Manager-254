"""NIST SP 800-63B-4 aligned password screening and length policy.

Enforces:
- Context-aware minimum length: 15 characters for single-factor (password-only)
  accounts, 8 characters when paired with MFA.
- No artificial character-composition rules or periodic rotation.
- Blocklist screening against compromised/common passwords, default seeds,
  repetitive/sequential strings, and account/service context terms.
- Optional online HaveIBeenPwned k-anonymity SHA-1 prefix check when enabled.
"""

from __future__ import annotations

import hashlib
from typing import Any

import httpx
import structlog

from app.core.config import settings
from app.core.default_passwords import is_default_password

logger = structlog.get_logger()

SINGLE_FACTOR_MIN_LENGTH = 15
MFA_MIN_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

_COMMON_BREACHED_CORPUS: frozenset[str] = frozenset(
    {
        "123456",
        "12345678",
        "123456789",
        "1234567890",
        "123456789012345",
        "00000000",
        "11111111",
        "123123123",
        "654321",
        "987654321",
        "abc123",
        "admin",
        "admin123",
        "admin1234",
        "administrator",
        "changeme",
        "changeme123",
        "estate",
        "estatemanager",
        "football",
        "iloveyou",
        "kenya123",
        "letmein",
        "monkey",
        "nairobi123",
        "passw0rd",
        "password",
        "password1",
        "password123",
        "password1234",
        "password12345",
        "qwerty",
        "qwerty123",
        "qwertyuiop",
        "silverbirch",
        "superman",
        "trustno1",
        "welcome",
        "welcome123",
    }
)

_CONTEXT_STOPWORDS: tuple[str, ...] = ("silverbirch", "estatemanager", "estate_manager")


def _is_sequential_or_repetitive(password: str) -> bool:
    lowered = password.lower()
    if len(set(lowered)) <= 3:
        return True
    digits = "01234567890123456789"
    alpha = "abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz"
    keyboard_rows = ("qwertyuiopasdfghjklzxcvbnm", "mnbvcxzlkjhgfdsapoiuytrewq")
    if len(lowered) >= 8:
        for seq in (digits, digits[::-1], alpha, alpha[::-1], *keyboard_rows):
            if lowered in seq:
                return True
    return False


async def _is_hibp_pwned(password: str) -> bool:
    """Check HIBP Pwned Passwords via k-anonymity (5-char SHA-1 prefix only)."""
    if not getattr(settings, "PASSWORD_HIBP_CHECK_ENABLED", False):
        return False
    digest = hashlib.sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
    prefix, suffix = digest[:5], digest[5:]
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(
                f"https://api.pwnedpasswords.com/range/{prefix}",
                headers={"Add-Padding": "true"},
            )
        if resp.status_code != 200:
            return False
        for line in resp.text.splitlines():
            part, _, count = line.partition(":")
            if part.strip().upper() == suffix and int(count.strip() or "0") > 0:
                return True
    except Exception as exc:
        logger.debug("hibp_check_skipped", error=type(exc).__name__)
    return False


async def validate_password_against_nist_policy(
    password: str,
    *,
    has_mfa: bool = False,
    email: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
    extra_context: list[str] | None = None,
) -> tuple[bool, str | None]:
    """Validate *password* against NIST SP 800-63B-4 rules.

    Returns ``(True, None)`` if acceptable or ``(False, reason)`` explaining why
    the password was rejected.
    """
    if not password or len(password) > MAX_PASSWORD_LENGTH:
        return False, f"Password must be at most {MAX_PASSWORD_LENGTH} characters."

    required_min = MFA_MIN_LENGTH if has_mfa else SINGLE_FACTOR_MIN_LENGTH
    if len(password) < required_min:
        if has_mfa:
            return False, f"Password must be at least {MFA_MIN_LENGTH} characters."
        return (
            False,
            f"Passwords without MFA must be at least {SINGLE_FACTOR_MIN_LENGTH} characters "
            "(choose a longer passphrase, no special symbol rules required).",
        )

    if is_default_password(password):
        return False, "Choose a password that is not a temporary estate default."

    normalized = password.strip().lower()
    stripped_core = normalized.rstrip("0123456789!@#$%^&*_-.")
    if normalized in _COMMON_BREACHED_CORPUS or stripped_core in _COMMON_BREACHED_CORPUS:
        return (
            False,
            "This password appears in known compromised/common password lists. Choose a unique passphrase.",
        )

    if _is_sequential_or_repetitive(password):
        return (
            False,
            "Password uses repetitive or sequential characters; choose a stronger passphrase.",
        )

    context_tokens: list[str] = list(_CONTEXT_STOPWORDS)
    if email and "@" in email:
        local = email.split("@", 1)[0].strip().lower()
        if len(local) >= 4:
            context_tokens.append(local)
    for token in (first_name, last_name, *(extra_context or [])):
        if token and len(token.strip()) >= 4:
            context_tokens.append(token.strip().lower())

    for token in context_tokens:
        if token and (normalized == token or stripped_core == token):
            return False, "Password must not match your name, email, or estate identifier."

    if await _is_hibp_pwned(password):
        return (
            False,
            "This password was found in an external data breach corpus. Choose a different passphrase.",
        )

    return True, None


__all__: list[Any] = [
    "MAX_PASSWORD_LENGTH",
    "MFA_MIN_LENGTH",
    "SINGLE_FACTOR_MIN_LENGTH",
    "validate_password_against_nist_policy",
]
