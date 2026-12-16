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

from datetime import date, datetime
from typing import Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agents import (
    accounting_agent,
    audit_agent,
    collections_agent,
    compliance_agent,
    data_quality_agent,
    finance_agent,
    forecast_agent,
    knowledge_agent,
    risk_agent,
)
from app.ai.services import rag_service
from app.core.deps import get_caller_estate_id, get_current_user, require_roles
from app.core.limiter import limiter
from app.db.session import get_db
from app.models.user import User
from app.services.accounting_agent_context import build_accounting_snapshot
from app.services.agent_dispatch import (
    REGISTRY_AGENT_IDS,
    build_control_center_insights,
    run_registry_agent,
)

# AI control center is staff-only (not residents/security gate officers).
router = APIRouter(
    dependencies=[Depends(require_roles("admin", "finance", "board", "superadmin"))]
)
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
    context: dict | None = Field(None, description="Optional context")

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
    confidence: float | None = None
    sources: list | None = None


class DataQualityRequest(BaseModel):
    """Data quality analysis request with validation."""

    member_records: list[dict] | None = Field(None, max_length=1000)
    property_records: list[dict] | None = Field(None, max_length=1000)
    financial_records: list[dict] | None = Field(None, max_length=1000)

    @field_validator("member_records", "property_records", "financial_records")
    @classmethod
    def validate_records(cls, v: list | None) -> list | None:
        """Ensure records list is not too large."""
        if v is None:
            return v
        if len(v) > 1000:
            raise ValueError("Maximum 1000 records allowed")
        return v


class CollectionsRequest(BaseModel):
    """Collections analysis request."""

    overdue_payments: list[dict]
    member_data: dict | None = None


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

    params: dict | None = Field(default_factory=dict)


class AccountingReviewRequest(BaseModel):
    """Books review as of a reporting date."""

    as_of_date: date | None = None


class JournalEntryLine(BaseModel):
    account_code: str | None = None
    debit: float = 0
    credit: float = 0


class JournalEntryReviewRequest(BaseModel):
    description: str | None = None
    lines: list[JournalEntryLine] = Field(default_factory=list, min_length=1)


class PeriodCloseRequest(BaseModel):
    period_label: str = Field(..., min_length=1, max_length=120)
    as_of_date: date | None = None


AGENT_REGISTRY = [
    {
        "id": "finance",
        "name": "Finance Agent",
        "description": "Cash flow forecast and financial health (GL-backed)",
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
    except Exception:
        logger.exception("ai_analysis_failed")
        raise HTTPException(status_code=500, detail="Analysis operation failed") from None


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
    except Exception:
        logger.exception("ai_analysis_failed")
        raise HTTPException(status_code=500, detail="Analysis operation failed") from None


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
    except Exception:
        logger.exception("ai_analysis_failed")
        raise HTTPException(status_code=500, detail="Analysis operation failed") from None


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
    except Exception:
        logger.exception("ai_analysis_failed")
        raise HTTPException(status_code=500, detail="Analysis operation failed") from None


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
    except Exception:
        logger.exception("ai_analysis_failed")
        raise HTTPException(status_code=500, detail="Analysis operation failed") from None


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
        raise HTTPException(status_code=500, detail="Control tests failed") from None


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
        raise HTTPException(status_code=500, detail="Books review failed") from None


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
        raise HTTPException(status_code=500, detail="Journal entry review failed") from None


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
        raise HTTPException(status_code=500, detail="Period close planning failed") from None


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
    except Exception:
        logger.exception("ai_analysis_failed")
        raise HTTPException(status_code=500, detail="Analysis operation failed") from None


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
    except Exception:
        logger.exception("ai_operation_failed")
        raise HTTPException(status_code=500, detail="Operation failed") from None


# ============================================================================
# Audit Endpoints
# ============================================================================

@router.post("/audit/transactions")
async def audit_transactions(
    transactions: list[dict],
    period: str | None = None,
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
    except Exception:
        logger.exception("ai_audit_failed")
        raise HTTPException(status_code=500, detail="Audit operation failed") from None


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
    except Exception:
        logger.exception("ai_audit_failed")
        raise HTTPException(status_code=500, detail="Audit operation failed") from None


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
    except Exception:
        logger.exception("ai_compliance_failed")
        raise HTTPException(status_code=500, detail="Compliance operation failed") from None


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
    except Exception:
        logger.exception("ai_compliance_failed")
        raise HTTPException(status_code=500, detail="Compliance operation failed") from None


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
    except Exception:
        logger.exception("ai_risk_assessment_failed")
        raise HTTPException(status_code=500, detail="Risk assessment failed") from None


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
    except Exception:
        logger.exception("ai_risk_assessment_failed")
        raise HTTPException(status_code=500, detail="Risk assessment failed") from None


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
    except Exception:
        logger.exception("ai_forecast_failed")
        raise HTTPException(status_code=500, detail="Forecast generation failed") from None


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
    except Exception:
        logger.exception("ai_forecast_failed")
        raise HTTPException(status_code=500, detail="Forecast generation failed") from None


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
    except Exception:
        logger.exception("ai_forecast_failed")
        raise HTTPException(status_code=500, detail="Forecast generation failed") from None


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
@limiter.limit("30/minute")
async def run_agent(
    request: Request,
    agent_id: str,
    body: AgentRunRequest = AgentRunRequest(),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Any:
    """Execute a specialist agent and return its latest analysis."""
    params = body.params or {}

    if agent_id not in REGISTRY_AGENT_IDS:
        raise HTTPException(status_code=404, detail=f"Unknown agent: {agent_id}")

    try:
        result = await run_registry_agent(agent_id, db, user.id, params)

        return {
            "status": "success",
            "agent_id": agent_id,
            "result": result,
            "ran_at": datetime.utcnow().isoformat(),
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


# ============================================================================
# Insights Dashboard
# ============================================================================

@router.get("/insights")
async def get_ai_insights(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Any:
    """Aggregate AI-generated insights for the control center."""
    insights = await build_control_center_insights(db, user.id)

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
@limiter.limit("20/minute")
async def upload_knowledge(
    request: Request,
    body: KnowledgeUploadRequest,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Upload a document into the RAG knowledge base."""
    org_id = str(get_caller_estate_id(current_user) or current_user.id)
    try:
        result = await rag_service.ingest_document(
            title=body.title,
            content=body.content,
            category=body.category,
            source="upload",
            organization_id=org_id,
        )
        return {"status": "success", **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=type(e).__name__) from e
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


@router.get("/knowledge/documents")
async def list_knowledge_documents(
    current_user: User = Depends(get_current_user),
) -> Any:
    """List documents indexed in the knowledge base."""
    org_id = str(get_caller_estate_id(current_user) or current_user.id)
    try:
        documents = await rag_service.list_documents(organization_id=org_id)
        return {
            "status": "success",
            "total": len(documents),
            "documents": documents,
        }
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


@router.post("/knowledge/search")
@limiter.limit("30/minute")
async def search_knowledge(
    request: Request,
    query: str = Query(..., min_length=1),
    categories: list[str] | None = Query(None),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Search the knowledge base using RAG retrieval."""
    org_id = str(get_caller_estate_id(current_user) or current_user.id)
    try:
        rag_result = await rag_service.query(question=query, organization_id=org_id)
        structured = await knowledge_agent.search_knowledge(query, categories)
        return {
            "status": "success",
            "answer": rag_result.get("response"),
            "confidence": rag_result.get("confidence"),
            "sources": rag_result.get("sources", []),
            "results": structured,
        }
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


@router.post("/knowledge/faq")
@limiter.limit("20/minute")
async def generate_faq(
    request: Request,
    topic: str,
    context: str | None = None,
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
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None


# ============================================================================
# Document Processing Endpoints
# ============================================================================

@router.post("/document/summarize")
@limiter.limit("20/minute")
async def summarize_document(
    request: Request,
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
    except Exception:
        raise HTTPException(status_code=500, detail="Operation failed") from None
