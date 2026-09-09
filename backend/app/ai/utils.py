"""Shared utilities for AI agent response parsing."""

from __future__ import annotations

import json
import re
from typing import Any, cast


def extract_json_from_text(text: str) -> dict[str, Any] | list[Any] | None:
    """Extract a JSON object or array from LLM response text."""
    if not text:
        return None

    stripped = text.strip()
    try:
        result = json.loads(stripped)
        return cast(dict[str, Any] | list[Any] | None, result)
    except json.JSONDecodeError:
        pass

    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", stripped)
    if fenced:
        try:
            result = json.loads(fenced.group(1).strip())
            return cast(dict[str, Any] | list[Any] | None, result)
        except json.JSONDecodeError:
            pass

    for pattern in (r"\{[\s\S]*\}", r"\[[\s\S]*\]"):
        match = re.search(pattern, stripped)
        if match:
            try:
                result = json.loads(match.group(0))
                return cast(dict[str, Any] | list[Any] | None, result)
            except json.JSONDecodeError:
                continue

    return None


def merge_llm_response(
    parsed: dict[str, Any] | list[Any] | None,
    fallback: dict[str, Any],
    *,
    text_key: str = "raw_analysis",
) -> dict[str, Any]:
    """Merge parsed LLM JSON into a fallback response dict."""
    result = dict(fallback)
    if parsed is None:
        return result
    if isinstance(parsed, dict):
        result.update(parsed)
    elif isinstance(parsed, list):
        result[text_key] = parsed
    return result


async def parse_agent_json(
    response: str,
    fallback: dict[str, Any],
    *,
    text_key: str = "raw_analysis",
) -> dict[str, Any]:
    """Parse an LLM response string into structured agent output."""
    parsed = extract_json_from_text(response)
    result = merge_llm_response(parsed, fallback, text_key=text_key)
    if parsed is None and response.strip():
        result[text_key] = response.strip()
    return result
