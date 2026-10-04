"""
AI Agents package for Estate Manager.

Re-exports specialist agents from the repository root ``ai/agents`` package.
Resolves the package from (in order):
1. ``/ai`` (Docker image / compose mount)
2. Repository-root ``ai/`` relative to this file
"""

from __future__ import annotations

import sys
from pathlib import Path

_candidates = [
    Path("/ai"),
    Path(__file__).resolve().parents[4] / "ai",
    Path(__file__).resolve().parents[3].parent / "ai",
]

for _root_ai in _candidates:
    _root_ai_str = str(_root_ai)
    if _root_ai.is_dir() and _root_ai_str not in sys.path:
        sys.path.insert(0, _root_ai_str)
        break

try:
    from agents import (  # noqa: E402
        AuditAgent,
        CollectionsAgent,
        ComplianceAgent,
        DataQualityAgent,
        EstateAssistantAgent,
        FinanceAgent,
        ForecastAgent,
        KnowledgeAgent,
        MeetingMinutesAgent,
        RiskAgent,
        SecurityAgent,
        AccountingAgent,
        audit_agent,
        collections_agent,
        compliance_agent,
        data_quality_agent,
        estate_assistant_agent,
        finance_agent,
        forecast_agent,
        knowledge_agent,
        meeting_minutes_agent,
        risk_agent,
        security_agent,
        accounting_agent,
    )
except ImportError as exc:  # pragma: no cover - development fallback
    raise ImportError(
        "Failed to import root ai/agents package. "
        "Ensure /ai is present in the image or the repository ai/ directory exists."
    ) from exc

__all__ = [
    "DataQualityAgent",
    "data_quality_agent",
    "CollectionsAgent",
    "collections_agent",
    "FinanceAgent",
    "finance_agent",
    "AuditAgent",
    "audit_agent",
    "SecurityAgent",
    "security_agent",
    "ComplianceAgent",
    "compliance_agent",
    "RiskAgent",
    "risk_agent",
    "ForecastAgent",
    "forecast_agent",
    "KnowledgeAgent",
    "knowledge_agent",
    "MeetingMinutesAgent",
    "meeting_minutes_agent",
    "EstateAssistantAgent",
    "estate_assistant_agent",
    "AccountingAgent",
    "accounting_agent",
]
