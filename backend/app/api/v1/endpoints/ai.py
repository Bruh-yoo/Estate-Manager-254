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
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator

from fastapi import APIRouter, Depends, HTTPException
from app.core.deps import get_current_user
from app.core.circuit_breaker import with_circuit_breaker
from app.ai.agents import (
    data_quality_agent,
    collections_agent,
    finance_agent,
    audit_agent,
    compliance_agent,
    risk_agent,
    forecast_agent,
    knowledge_agent,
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


# ============================================================================
# Chat Assistant Endpoints (EstateGPT)
# ============================================================================

@router.post("/chat", response_model=AIQueryResponse)
@with_circuit_breaker("openai", fail_max=5, reset_timeout=60)
async def chat_with_assistant(
    query_data: AIQueryRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Chat with the EstateGPT AI assistant.

    This endpoint processes natural language queries about the estate
    and returns relevant information.

    Args:
        query_data: Query with context

    Returns:
        AIQueryResponse with answer and confidence score
    """
    try:
        response = await rag_service.query(
            question=query_data.query,
            context=query_data.context.get("text") if query_data.context else None,
        )
        return AIQueryResponse(
            response=response.get("response", ""),
            confidence=response.get("confidence", 0.95),
            sources=response.get("sources", []),
        )
    except Exception as e:
        logger.error("ai_chat_error", error=str(e))
        # Return fallback response instead of error
        return AIQueryResponse(
            response="The AI assistant is temporarily unavailable. Please try again later.",
            confidence=0.0,
            sources=[],
        )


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
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


@router.post("/collections/reminder")
async def generate_reminder(
    member_id: str,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Generate a payment reminder message for a member.
    """
    try:
        return {
            "status": "success",
            "message": "Reminder generation will be available once member module is integrated",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Audit error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Audit error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Compliance error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Compliance error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Risk error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Risk error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Forecast error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Forecast error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Forecast error: {str(e)}")


# ============================================================================
# Knowledge Endpoints
# ============================================================================

@router.post("/knowledge/search")
async def search_knowledge(
    query: str,
    categories: Optional[list[str]] = None,
    _: Any = Depends(get_current_user),
) -> Any:
    """
    Search the knowledge base.
    """
    try:
        results = await knowledge_agent.search_knowledge(query, categories)
        return {
            "status": "success",
            "results": results,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Knowledge error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Knowledge error: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Summarization error: {str(e)}")
