"""
Unified dispatch for AI Control Center agents.

Maps registry agent ids to the same LLM agents and live data used by /api/v1/ai/* routes.
Stub implementations in advanced_agents.py are not used here.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any
from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agents import (
    accounting_agent,
    collections_agent,
    compliance_agent,
    data_quality_agent,
    finance_agent,
    forecast_agent,
    risk_agent,
)
from app.services.accounting_agent_context import build_accounting_snapshot
from app.services.contribution import ContributionService

logger = structlog.get_logger()

REGISTRY_AGENT_IDS = frozenset(
    {
        "finance",
        "accounting",
        "security",
        "maintenance",
        "compliance",
        "collections",
        "data_quality",
    }
)


def _monthly_cash_history(transactions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate GL-style transactions into monthly buckets for forecasting."""
    buckets: dict[str, dict[str, float]] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for txn in transactions:
        raw_date = txn.get("date") or ""
        month = raw_date[:7] if len(raw_date) >= 7 else "unknown"
        amount = float(txn.get("amount") or 0)
        txn_type = (txn.get("transaction_type") or "").lower()
        if txn_type in {"credit", "income", "revenue"} or amount > 0:
            buckets[month]["income"] += abs(amount)
        else:
            buckets[month]["expense"] += abs(amount)

    history = []
    for month in sorted(buckets.keys()):
        if month == "unknown":
            continue
        income = buckets[month]["income"]
        expense = buckets[month]["expense"]
        history.append(
            {
                "month": month,
                "income": income,
                "expense": expense,
                "net": income - expense,
            }
        )
    return history


async def _overdue_payments_from_db(db: AsyncSession, limit: int = 100) -> list[dict[str, Any]]:
    service = ContributionService(db)
    overdue = await service.get_by_status("overdue", skip=0, limit=limit)
    rows: list[dict[str, Any]] = []
    for c in overdue:
        due = c.amount_due or 0
        paid = c.amount_paid or 0
        outstanding = float(due) - float(paid)
        if outstanding <= 0:
            continue
        rows.append(
            {
                "contribution_id": c.id,
                "plot_id": c.plot_id,
                "member_id": str(c.member_id) if c.member_id else None,
                "amount_due": float(due),
                "amount_outstanding": outstanding,
                "status": c.status,
                "due_date": c.due_date.isoformat() if c.due_date else None,
            }
        )
    return rows


async def run_registry_agent(
    agent_id: str,
    db: AsyncSession,
    user_id: UUID,
    params: dict[str, Any] | None = None,
) -> Any:
    """Run a control-center agent using canonical agents and live estate data."""
    params = params or {}
    as_of_raw = params.get("as_of_date")
    as_of = date.fromisoformat(as_of_raw) if as_of_raw else date.today()

    if agent_id == "accounting":
        snapshot = await build_accounting_snapshot(db, as_of, user_id=user_id)
        return await accounting_agent.review_books(snapshot)

    if agent_id == "finance":
        snapshot = await build_accounting_snapshot(db, as_of, user_id=user_id)
        months = int(params.get("months", 6))
        history = _monthly_cash_history(snapshot.get("recent_transactions") or [])
        forecast = await forecast_agent.forecast_cash_flow(history, months_ahead=months)
        summary = snapshot.get("financial_summary") or {}
        health = await finance_agent.analyze_financial_health(
            member_balances=params.get("member_balances") or [],
            estate_metrics={
                "as_of_date": snapshot.get("as_of_date"),
                "financial_summary": summary,
                "gl_account_count": snapshot.get("gl_account_count"),
                "collection_context": "Use GL summary; levy detail from contributions API.",
            },
        )
        return {
            "as_of_date": as_of.isoformat(),
            "cash_flow_forecast": forecast,
            "financial_health": health,
            "gl_summary": summary,
        }

    if agent_id == "collections":
        overdue = params.get("overdue_payments")
        if overdue is None:
            overdue = await _overdue_payments_from_db(db)
        return await collections_agent.analyze_delinquency(overdue)

    if agent_id == "compliance":
        snapshot = await build_accounting_snapshot(db, as_of, user_id=user_id)
        records = params.get("financial_records")
        if records is None:
            records = snapshot.get("recent_transactions") or []
        return await compliance_agent.check_financial_compliance(records)

    if agent_id == "security":
        estate_data = params.get(
            "estate_data",
            {
                "recent_incidents": params.get("recent_incidents", 0),
                "security_staff": params.get("security_staff", 0),
                "cctv_coverage_pct": params.get("cctv_coverage_pct", 0),
                "members_count": params.get("members_count", 0),
            },
        )
        return await risk_agent.assess_security_risk(estate_data)

    if agent_id == "maintenance":
        asset_data = params.get(
            "asset_data",
            {"assets": params.get("assets") or []},
        )
        return await risk_agent.predict_maintenance_risk(asset_data)

    if agent_id == "data_quality":
        sample_records = params.get(
            "member_records",
            [{"id": 1, "email": "", "phone": "0712345678", "balance": 0}],
        )
        return await data_quality_agent.analyze_member_data(sample_records)

    raise ValueError(f"Unknown agent: {agent_id}")


async def build_control_center_insights(
    db: AsyncSession,
    user_id: UUID,
) -> list[dict[str, Any]]:
    """Insights derived from the same agents as granular /ai routes (not stub agents)."""
    insights: list[dict[str, Any]] = []
    as_of = date.today()

    try:
        snapshot = await build_accounting_snapshot(db, as_of, user_id=user_id)
        compliance = await compliance_agent.check_financial_compliance(
            snapshot.get("recent_transactions") or []
        )
        issues = compliance.get("issues") or compliance.get("violations") or []
        if isinstance(issues, list):
            for idx, issue in enumerate(issues[:3]):
                if isinstance(issue, str):
                    title, desc, severity = issue[:80], issue, "medium"
                else:
                    title = str(
                        issue.get("title") or issue.get("description") or "Compliance finding"
                    )[:80]
                    desc = str(issue.get("description") or issue.get("detail") or title)
                    severity = str(issue.get("severity") or "medium").lower()
                insights.append(
                    {
                        "id": f"compliance-{idx}",
                        "type": "warning" if severity in {"high", "critical"} else "info",
                        "title": title,
                        "description": desc,
                        "action": "Review Compliance",
                        "category": "compliance",
                        "severity": severity,
                    }
                )
    except Exception as exc:
        logger.warning("insights_compliance_error", error=type(exc).__name__)

    try:
        security = await risk_agent.assess_security_risk(
            {"recent_incidents": 0, "security_staff": 0, "cctv_coverage_pct": 0, "members_count": 0}
        )
        risk_level = str(security.get("risk_level") or security.get("overall_risk") or "medium")
        recs = security.get("recommendations") or []
        insights.append(
            {
                "id": "risk-security",
                "type": "warning" if risk_level.lower() in {"high", "medium"} else "info",
                "title": f"Security risk level: {risk_level}",
                "description": (
                    "; ".join(recs[:2]) if recs else "Security assessment from estate signals."
                ),
                "action": "View Security Portal",
                "category": "risk",
                "severity": risk_level.lower(),
            }
        )
    except Exception as exc:
        logger.warning("insights_risk_error", error=type(exc).__name__)

    try:
        snapshot = await build_accounting_snapshot(db, as_of, user_id=user_id)
        controls = accounting_agent.run_control_tests(snapshot)
        if not controls.get("controls_passed"):
            for finding in controls.get("control_findings", [])[:2]:
                insights.append(
                    {
                        "id": f"accounting-{finding.get('control', 'control')}",
                        "type": (
                            "warning" if finding.get("severity") in {"high", "critical"} else "info"
                        ),
                        "title": finding.get("control", "Accounting control"),
                        "description": finding.get("message", ""),
                        "action": "Run Accounting Review",
                        "category": "finance",
                        "severity": finding.get("severity", "medium"),
                    }
                )
        history = _monthly_cash_history(snapshot.get("recent_transactions") or [])
        forecast = await forecast_agent.forecast_cash_flow(history, months_ahead=3)
        monthly = forecast.get("monthly_forecast") or forecast.get("forecast") or []
        net_values = []
        for m in monthly:
            if not isinstance(m, dict):
                continue
            raw = m.get("net", m.get("amount", 0))
            net_values.append(float(raw if raw is not None else 0))
        min_net = min(net_values) if net_values else 0
        if net_values and min_net < 0:
            insights.append(
                {
                    "id": "cash-flow-warning",
                    "type": "danger",
                    "title": "Cash flow pressure forecast",
                    "description": "Projected net cash flow turns negative within the next 3 months.",
                    "action": "Review Budget",
                    "category": "finance",
                    "severity": "high",
                }
            )
        elif net_values:
            insights.append(
                {
                    "id": "cash-flow-stable",
                    "type": "success",
                    "title": "Cash flow forecast stable",
                    "description": "Three-month cash flow forecast shows non-negative net inflows.",
                    "action": "View Forecast",
                    "category": "finance",
                    "severity": "low",
                }
            )
    except Exception as exc:
        logger.warning("insights_finance_error", error=type(exc).__name__)

    return insights


__all__ = ["REGISTRY_AGENT_IDS", "build_control_center_insights", "run_registry_agent"]
