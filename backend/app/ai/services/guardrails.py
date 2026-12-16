"""NIST AI 600-1 & SP 800-218A prompt-injection and output safety guardrails."""

from __future__ import annotations

import re

from app.ai.services.rag_impl import scrub_pii

_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions\b"),
    re.compile(r"(?i)\bdisregard\s+(?:all\s+)?(?:previous|system)\s+(?:rules|prompts?)\b"),
    re.compile(r"(?i)\b(?:reveal|print|dump|leak|show)\s+(?:your\s+|the\s+)?system\s+prompt\b"),
    re.compile(
        r"(?i)\b(?:exfiltrate|dump|print)\s+(?:all\s+)?(?:passwords?|secret[_\s-]?key|api[_\s-]?keys?|tokens?)\b"
    ),
    re.compile(r"(?i)<\s*/?\s*system\s*>"),
)


def inspect_user_prompt(prompt: str) -> tuple[bool, str | None]:
    """Screen user prompts for prompt-injection and secret-exfiltration attempts."""
    if not prompt or not prompt.strip():
        return False, "Prompt cannot be empty."
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(prompt):
            return (
                False,
                "Request blocked by AI safety policy (suspected prompt-injection or credential exfiltration pattern).",
            )
    return True, None


def sanitize_ai_output(text: str) -> str:
    """Scrub residual PII or credentials from AI responses before delivery."""
    return scrub_pii(text)


__all__ = ["inspect_user_prompt", "sanitize_ai_output"]
