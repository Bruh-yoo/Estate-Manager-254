"""
AI endpoints.

This module provides the AI API endpoints:
- Chat assistant interface (EstateGPT)
- Data Quality analysis
- Collections analysis
- Finance analysis
- Audit analysis
- Compliance monitoring
- Risk assessment
- Forecast generation
- Document processing
"""

import structlog
from datetime import date, datetime
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.ai.agents import (
    accounting_agent,
    data_quality_agent,
    collections_agent,
    finance_agent,
    audit_agent,
    compliance_agent,
    risk_agent,
    forecast_agent,
    knowledge_agent,
)
from app.services.accounting_agent_context import build_accounting_snapshot
from app.ai.agents.advanced_agents import (
    advanced_collections_agent,
    advanced_compliance_agent,
    advanced_risk_agent,
    advanced_forecast_agent,
)
from app.ai.services import rag_service

router = APIRouter()
logger = structlog.get_logger()


# Request/Response schemas
class AIQueryRequest(BaseModel):
    """AI query request with validation."""

    query: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Query must be 3-1000 characters"
    )
    context: Optional[dict] = Field(None, description="Optional context")

    @field_validator("query")
    @classmethod
    def validate_query(cls, v: str) -> str:
        """Ensure query is not just whitespace."""
        if not v.strip():
            raise ValueError("Query cannot be empty or whitespace")
        return v.strip()


class AIQueryResponse(BaseModel):
    """AI query response."""

    response: str
    confidence: Optional[float] = None
    sources: Optional[list] = None


class DataQualityRequest(BaseModel):
    """Data quality analysis request with validation."""

    member_records: Optional[list[dict]] = Field(None, max_length=1000)
    property_records: Optional[list[dict]] = Field(None, max_length=1000)
    financial_records: Optional[list[dict]] = Field(None, max_length=1000)

    @field_validator("member_records", "property_records", "financial_records")
    @classmethod
    def validate_records(cls, v: Optional[list]) -> Optional[list]:
        """Ensure records list is not too large."""
        if v is None:
            return v
        if len(v) > 1000:
            raise ValueError("Maximum 1000 records allowed")
        return v


class CollectionsRequest(BaseModel):
    """Collections analysis request."""

    overdue_payments: list[dict]
    member_data: Optional[dict] = None


class CashFlowRequest(BaseModel):
    """Cash flow analysis request."""

    income_data: list[dict]
    expense_data: list[dict]


class ForecastRequest(BaseModel):
    """Forecast request."""

    historical_data: list[dict]
    months_ahead: int = 6


class KnowledgeUploadRequest(BaseModel):
    """Upload text into the RAG knowledge base."""

    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=10, max_length=50000)
    category: str = Field(default="general", max_length=50)


class AgentRunRequest(BaseModel):
    """Optional payload when running an agent."""

    params: Optional[dict] = Field(default_factory=dict)


class AccountingReviewRequest(BaseModel):
    """Books review as of a reporting date."""

    as_of_date: Optional[date] = None


class JournalEntryLine(BaseModel):
    account_code: Optional[str] = None
    debit: float = 0
    credit: float = 0


class JournalEntryReviewRequest(BaseModel):
    description: Optional[str] = None
    lines: list[JournalEntryLine] = Field(default_factory=list, min_length=1)


class PeriodCloseRequest(BaseModel):
    period_label: str = Field(..., min_length=1, max_length=120)
    as_of_date: Optional[date] = None


AGENT_REGISTRY = [
    {
        "id": "finance",
        "name": "Finance Agent",
        "description": "Collections, arrears, forecasting",
        "category": "finance",
        "color": "#45D15A",
    },
    {
        "id": "accounting",
        "name": "Accounting Agent",
        "description": "CPA-style GL review, controls, period close",
        "category": "finance",
        "color": "#35A839",
    },
    {
        "id": "security",
        "name": "Security Agent",
        "description": "Threat detection, incident analysis",
        "category": "security",
        "color": "#FF5252",
    },
    {
        "id": "maintenance",
        "name": "Maintenance Agent",
        "description": "Predictive maintenance, scheduling",
        "category": "maintenance",
        "color": "#F9B233",
    },
    {
        "id": "compliance",
        "name": "Compliance Agent",
        "description": "Audit trails, regulatory checks",
        "category": "compliance",
        "color": "#2DB7FF",
    },
    {
        "id": "collections",
        "name": "Collections Agent",
        "description": "Automated reminders, payment tracking",
        "category": "collections",
        "color": "#6CFF74",
    },
    {
        "id": "data_quality",
        "name": "Data Quality Agent",
        "description": "Deduplication, validation, enrichment",
        "category": "data",
        "color": "#C9CED6",
    },
]


# ============================================================================
# Data Quality Endpoints
# ============================================================================

@router.post("/analyze/members")
async def analyze_members(
    request: DataQualityRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Analyze member data quality.

    Returns data quality report with issues and recommendations.
    """
    if not request.member_records:
        raise HTTPException(status_code=400, detail="Member records required")

    try:
        analysis = await data_quality_agent.analyze_member_data(request.member_records)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_analysis_failed"); raise HTTPException(status_code=500, detail="Analysis operation failed")


@router.post("/analyze/properties")
async def analyze_properties(
    request: DataQualityRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Analyze property data quality.
    """
    if not request.property_records:
        raise HTTPException(status_code=400, detail="Property records required")

    try:
        analysis = await data_quality_agent.analyze_property_data(request.property_records)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_analysis_failed"); raise HTTPException(status_code=500, detail="Analysis operation failed")


@router.post("/analyze/financial")
async def analyze_financial(
    request: DataQualityRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Analyze financial data quality.
    """
    if not request.financial_records:
        raise HTTPException(status_code=400, detail="Financial records required")

    try:
        analysis = await data_quality_agent.analyze_financial_data(request.financial_records)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_analysis_failed"); raise HTTPException(status_code=500, detail="Analysis operation failed")


# ============================================================================
# Finance Endpoints
# ============================================================================

@router.post("/finance/cash-flow")
async def analyze_cash_flow(
    request: CashFlowRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Analyze cash flow patterns.
    """
    try:
        analysis = await finance_agent.analyze_cash_flow(
            request.income_data,
            request.expense_data,
        )
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_analysis_failed"); raise HTTPException(status_code=500, detail="Analysis operation failed")


@router.post("/finance/health")
async def analyze_financial_health(
    member_balances: list[dict],
    estate_metrics: dict,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Analyze financial health of the estate.
    """
    try:
        analysis = await finance_agent.analyze_financial_health(
            member_balances, estate_metrics
        )
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_analysis_failed"); raise HTTPException(status_code=500, detail="Analysis operation failed")


# ============================================================================
# Accounting Agent (certified accountant principles)
# ============================================================================

@router.get("/accounting/principles")
async def list_accounting_principles(_: Any = Depends(get_current_user)) -> Any:
    """Reference list of professional accounting principles used by the agent."""
    return {
        "status": "success",
        "principles": accounting_agent.list_principles(),
    }


@router.post("/accounting/controls")
async def run_accounting_controls(
    request: AccountingReviewRequest = AccountingReviewRequest(),
    db: AsyncSession = Depends(get_db),
    _: Any = Depends(get_current_user),
) -> Any:
    """Deterministic control tests on live GL data (no LLM)."""
    as_of = request.as_of_date or date.today()
    try:
        snapshot = await build_accounting_snapshot(db, as_of)
        controls = accounting_agent.run_control_tests(snapshot)
        return {
            "status": "success",
            "as_of_date": as_of.isoformat(),
            "controls": controls,
        }
    except Exception:
        logger.exception("accounting_controls_failed")
        raise HTTPException(status_code=500, detail="Control tests failed")


@router.post("/accounting/review")
async def review_accounting_books(
    request: AccountingReviewRequest = AccountingReviewRequest(),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Any:
    """Full books review: control tests plus CPA-style narrative."""
    as_of = request.as_of_date or date.today()
    try:
        snapshot = await build_accounting_snapshot(db, as_of, user_id=user.id)
        review = await accounting_agent.review_books(snapshot)
        return {
            "status": "success",
            "as_of_date": as_of.isoformat(),
            "review": review,
        }
    except Exception:
        logger.exception("accounting_review_failed")
        raise HTTPException(status_code=500, detail="Books review failed")


@router.post("/accounting/journal-entry")
async def review_journal_entry(
    request: JournalEntryReviewRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """Validate a proposed journal entry against double-entry rules."""
    try:
        entry = {
            "description": request.description,
            "lines": [line.model_dump() for line in request.lines],
        }
        result = await accounting_agent.review_journal_entry(entry)
        return {"status": "success", "review": result}
    except Exception:
        logger.exception("journal_entry_review_failed")
        raise HTTPException(status_code=500, detail="Journal entry review failed")


@router.post("/accounting/period-close")
async def accounting_period_close(
    request: PeriodCloseRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Any:
    """Generate period-end close checklist with blockers from live controls."""
    as_of = request.as_of_date or date.today()
    try:
        snapshot = await build_accounting_snapshot(db, as_of, user_id=user.id)
        checklist = await accounting_agent.period_close_checklist(
            request.period_label,
            snapshot,
        )
        return {
            "status": "success",
            "period_label": request.period_label,
            "as_of_date": as_of.isoformat(),
            "close_plan": checklist,
        }
    except Exception:
        logger.exception("period_close_failed")
        raise HTTPException(status_code=500, detail="Period close planning failed")


# ============================================================================
# Collections Endpoints
# ============================================================================

@router.post("/collections/deliver")
async def analyze_deliveries(
    request: CollectionsRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Analyze delinquent payments and generate collection strategy.
    """
    try:
        analysis = await collections_agent.analyze_delinquency(request.overdue_payments)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_analysis_failed"); raise HTTPException(status_code=500, detail="Analysis operation failed")


@router.post("/collections/reminder")
async def generate_reminder(
    member_id: str,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Generate a payment reminder message for a member.
    """
    try:
        message = await collections_agent.generate_reminder_message(
            member={"id": member_id},
            overdue_amount=0,
            due_date=datetime.utcnow(),
        )
        return {
            "status": "success",
            "member_id": member_id,
            "message": message,
        }
    except Exception as e:
        logger.exception("ai_operation_failed"); raise HTTPException(status_code=500, detail="Operation failed")


# ============================================================================
# Audit Endpoints
# ============================================================================

@router.post("/audit/transactions")
async def audit_transactions(
    transactions: list[dict],
    period: Optional[str] = None,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Audit financial transactions for irregularities.
    """
    try:
        analysis = await audit_agent.audit_transactions(transactions, period)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_audit_failed"); raise HTTPException(status_code=500, detail="Audit operation failed")


@router.post("/audit/members")
async def audit_members(
    member_data: list[dict],
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Audit member records for completeness.
    """
    try:
        analysis = await audit_agent.audit_members(member_data)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_audit_failed"); raise HTTPException(status_code=500, detail="Audit operation failed")


# ============================================================================
# Compliance Endpoints
# ============================================================================

@router.post("/compliance/data-protection")
async def check_data_protection(
    data_practices: dict,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Check compliance with Kenya Data Protection Act.
    """
    try:
        analysis = await compliance_agent.check_data_protection_compliance(data_practices)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_compliance_failed"); raise HTTPException(status_code=500, detail="Compliance operation failed")


@router.post("/compliance/financial")
async def check_financial_compliance(
    financial_records: list[dict],
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Check financial compliance with KRA requirements.
    """
    try:
        analysis = await compliance_agent.check_financial_compliance(financial_records)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_compliance_failed"); raise HTTPException(status_code=500, detail="Compliance operation failed")


# ============================================================================
# Risk Endpoints
# ============================================================================

@router.post("/risk/payment-default")
async def predict_payment_default(
    member_data: dict,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Predict payment default risk for a member.
    """
    try:
        analysis = await risk_agent.predict_payment_default(member_data)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_risk_assessment_failed"); raise HTTPException(status_code=500, detail="Risk assessment failed")


@router.post("/risk/security")
async def assess_security_risk(
    estate_data: dict,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Assess security risk level for the estate.
    """
    try:
        analysis = await risk_agent.assess_security_risk(estate_data)
        return {
            "status": "success",
            "analysis": analysis,
        }
    except Exception as e:
        logger.exception("ai_risk_assessment_failed"); raise HTTPException(status_code=500, detail="Risk assessment failed")


# ============================================================================
# Forecast Endpoints
# ============================================================================

@router.post("/forecast/cash-flow")
async def forecast_cash_flow(
    request: ForecastRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Forecast future cash flow.
    """
    try:
        forecast = await forecast_agent.forecast_cash_flow(
            request.historical_data,
            request.months_ahead,
        )
        return {
            "status": "success",
            "forecast": forecast,
        }
    except Exception as e:
        logger.exception("ai_forecast_failed"); raise HTTPException(status_code=500, detail="Forecast generation failed")


@router.post("/forecast/collections")
async def forecast_collections(
    member_data: list[dict],
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Forecast expected collections.
    """
    try:
        forecast = await forecast_agent.forecast_collections(member_data)
        return {
            "status": "success",
            "forecast": forecast,
        }
    except Exception as e:
        logger.exception("ai_forecast_failed"); raise HTTPException(status_code=500, detail="Forecast generation failed")


@router.post("/forecast/member-growth")
async def forecast_member_growth(
    current_members: int,
    growth_history: list[dict],
    months_ahead: int = 12,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Forecast member growth.
    """
    try:
        forecast = await forecast_agent.forecast_member_growth(
            current_members, growth_history, months_ahead
        )
        return {
            "status": "success",
            "forecast": forecast,
        }
    except Exception as e:
        logger.exception("ai_forecast_failed"); raise HTTPException(status_code=500, detail="Forecast generation failed")


# ============================================================================
# Agent Control Center
# ============================================================================

@router.get("/agents/status")
async def get_agents_status(_: Any = Depends(get_current_user)) -> Any:
    """Return registered AI agents for the control center UI."""
    return {
        "status": "success",
        "active_count": len(AGENT_REGISTRY),
        "agents": AGENT_REGISTRY,
    }


@router.post("/agents/{agent_id}/run")
async def run_agent(
    agent_id: str,
    request: AgentRunRequest = AgentRunRequest(),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Any:
    """Execute a specialist agent and return its latest analysis."""
    params = request.params or {}

    try:
        if agent_id == "finance":
            result = await advanced_forecast_agent.forecast_cash_flow(
                int(params.get("months", 6))
            )
        elif agent_id == "security":
            result = await risk_agent.assess_security_risk(
                params.get(
                    "estate_data",
                    {"recent_incidents": 2, "security_staff": 4, "cctv_coverage_pct": 75, "members_count": 200},
                )
            )
        elif agent_id == "maintenance":
            result = await risk_agent.predict_maintenance_risk(
                params.get(
                    "asset_data",
                    {"assets": [{"id": 1, "days_since_last_maintenance": 200}]},
                )
            )
        elif agent_id == "compliance":
            result = await advanced_compliance_agent.audit_compliance_status()
        elif agent_id == "collections":
            member_id = int(params.get("member_id", 1))
            result = await advanced_collections_agent.execute(member_id=member_id)
        elif agent_id == "data_quality":
            sample_records = params.get(
                "member_records",
                [{"id": 1, "email": "", "phone": "0712345678", "balance": 0}],
            )
            result = await data_quality_agent.analyze_member_data(sample_records)
        elif agent_id == "accounting":
            as_of_raw = params.get("as_of_date")
            as_of = date.fromisoformat(as_of_raw) if as_of_raw else date.today()
            snapshot = await build_accounting_snapshot(db, as_of, user_id=user.id)
            result = await accounting_agent.review_books(snapshot)
        else:
            raise HTTPException(status_code=404, detail=f"Unknown agent: {agent_id}")

        return {
            "status": "success",
            "agent_id": agent_id,
            "result": result,
            "ran_at": datetime.utcnow().isoformat(),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Operation failed")


# ============================================================================
# Insights Dashboard
# ============================================================================

@router.get("/insights")
async def get_ai_insights(_: Any = Depends(get_current_user)) -> Any:
    """Aggregate AI-generated insights for the control center."""
    insights: list[dict[str, Any]] = []

    try:
        violations = await advanced_compliance_agent.identify_violations()
        for violation in violations[:3]:
            severity = violation.get("severity", "medium")
            insights.append(
                {
                    "id": f"compliance-{violation.get('id')}",
                    "type": "warning" if severity in {"high", "critical"} else "info",
                    "title": violation.get("description", "Compliance issue detected")[:80],
                    "description": violation.get("description", ""),
                    "action": "Review Compliance",
                    "category": "compliance",
                    "severity": severity,
                }
            )
    except Exception as e:
        logger.warning("insights_compliance_error", error=type(e).__name__)

    try:
        scorecard = await advanced_risk_agent.generate_risk_scorecard()
        insights.append(
            {
                "id": "risk-scorecard",
                "type": "warning" if scorecard.get("risk_level") == "Medium" else "info",
                "title": f"Overall risk level: {scorecard.get('risk_level', 'Unknown')}",
                "description": "; ".join(scorecard.get("recommendations", [])[:2])
                or "Risk scorecard generated from current estate signals.",
                "action": "View Risk Scorecard",
                "category": "risk",
                "severity": scorecard.get("risk_level", "medium").lower(),
            }
        )
    except Exception as e:
        logger.warning("insights_risk_error", error=type(e).__name__)

    try:
        forecast = await advanced_forecast_agent.forecast_cash_flow(3)
        net_values = [
            month.get("net", 0)
            for month in forecast.get("forecast_data", {}).values()
        ]
        min_net = min(net_values) if net_values else 0
        if min_net < 0:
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
        else:
            insights.append(
                {
                    "id": "cash-flow-stable",
                    "type": "success",
                    "title": "Cash flow forecast stable",
                    "description": "Three-month cash flow forecast shows positive net inflows.",
                    "action": "View Forecast",
                    "category": "finance",
                    "severity": "low",
                }
            )
    except Exception as e:
        logger.warning("insights_forecast_error", error=type(e).__name__)

    risk_level = "Medium"
    for item in insights:
        if item.get("severity") in {"high", "critical"}:
            risk_level = "High"
            break

    return {
        "status": "success",
        "insights": insights,
        "kpis": {
            "ai_score": max(55, 100 - len(insights) * 5),
            "risk_level": risk_level,
            "insight_count": len(insights),
            "automation_tasks": len(AGENT_REGISTRY),
        },
    }


# ============================================================================
# Knowledge Endpoints
# ============================================================================

@router.post("/knowledge/upload")
async def upload_knowledge(
    request: KnowledgeUploadRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """Upload a document into the RAG knowledge base."""
    try:
        result = await rag_service.ingest_document(
            title=request.title,
            content=request.content,
            category=request.category,
            source="upload",
        )
        return {"status": "success", **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=type(e).__name__)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Operation failed")


@router.get("/knowledge/documents")
async def list_knowledge_documents(_: Any = Depends(get_current_user)) -> Any:
    """List documents indexed in the knowledge base."""
    try:
        documents = await rag_service.list_documents()
        return {
            "status": "success",
            "total": len(documents),
            "documents": documents,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail="Operation failed")


@router.post("/knowledge/search")
async def search_knowledge(
    query: str = Query(..., min_length=1),
    categories: Optional[list[str]] = Query(None),
    _: Any = Depends(get_current_user),
) -> Any:
    """Search the knowledge base using RAG retrieval."""
    try:
        rag_result = await rag_service.query(question=query)
        structured = await knowledge_agent.search_knowledge(query, categories)
        return {
            "status": "success",
            "answer": rag_result.get("response"),
            "confidence": rag_result.get("confidence"),
            "sources": rag_result.get("sources", []),
            "results": structured,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail="Operation failed")


@router.post("/knowledge/faq")
async def generate_faq(
    topic: str,
    context: Optional[str] = None,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Generate FAQ for a topic.
    """
    try:
        faq = await knowledge_agent.generate_faq(topic, context)
        return {
            "status": "success",
            "faq": faq,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail="Operation failed")


# ============================================================================
# Document Processing Endpoints
# ============================================================================

@router.post("/document/summarize")
async def summarize_document(
    text: str,
    max_length: int = 500,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Summarize a document using AI.
    """
    try:
        summary = await rag_service.summarize(text, max_length=max_length)
        return {
            "status": "success",
            "summary": summary,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail="Operation failed")
