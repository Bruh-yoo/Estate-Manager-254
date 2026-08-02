"""
AI Agents package for Estate Manager.

Re-exports specialist agents from the repository root ``ai/agents`` package.
"""

from __future__ import annotations

import sys
from pathlib import Path

_root_ai = Path(__file__).resolve().parents[4] / "ai"
_root_ai_str = str(_root_ai)
if _root_ai.exists() and _root_ai_str not in sys.path:
    sys.path.insert(0, _root_ai_str)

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
    )
except ImportError as exc:  # pragma: no cover - development fallback
    raise ImportError(
        "Failed to import root ai/agents package. "
        "Ensure the repository ai/agents directory is present."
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
]
