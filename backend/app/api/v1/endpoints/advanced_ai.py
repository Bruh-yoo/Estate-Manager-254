"""
Legacy prefixed AI endpoints (/api/v1/ai/advanced/*).

These routes call the same canonical agents as /api/v1/ai/* (collections, compliance,
risk, forecast). Prefer the non-advanced paths for new clients; this router remains
for backward-compatible integrations.
"""

from datetime import datetime
from typing import Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.ai.agents import (
    collections_agent,
    compliance_agent,
    forecast_agent,
    risk_agent,
)
from app.core.deps import get_current_user, require_roles

router = APIRouter(dependencies=[Depends(require_roles("admin", "finance", "board", "superadmin"))])
logger = structlog.get_logger()


# ==================== Request Schemas ====================


class CollectionsAnalyzeRequest(BaseModel):
    overdue_payments: list[dict] = Field(default_factory=list)
    member_data: dict | None = None


class ComplianceCheckRequest(BaseModel):
    compliance_type: str = Field(..., description="data_protection, financial, meeting, governance")
    data: dict = Field(default_factory=dict)


class RiskAssessRequest(BaseModel):
    risk_type: str = Field(..., description="payment_default, security, maintenance")
    data: dict = Field(default_factory=dict)


class ForecastRequest(BaseModel):
    forecast_type: str = Field(..., description="cash_flow, collections, member_growth")
    historical_data: list[dict] = Field(default_factory=list)
    months_ahead: int = 6
    member_data: list[dict] = Field(default_factory=list)


# ==================== COLLECTIONS AI ENDPOINTS ====================


@router.post("/collections/analyze")
async def analyze_arrears(
    request: CollectionsAnalyzeRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """Analyze overdue payments and generate collection recommendations."""
    try:
        analysis = await collections_agent.analyze_delinquency(request.overdue_payments)
        return {
            "success": True,
            "analysis": analysis,
            "timestamp": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("collections_analyze_arrears_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to analyze member arrears") from e


@router.post("/collections/risk")
async def predict_default_risk(
    member_data: dict,
    _: Any = Depends(get_current_user),
) -> Any:
    """Predict default risk for a member."""
    try:
        result = await risk_agent.predict_payment_default(member_data)
        return {
            "member_data": member_data,
            "risk_assessment": result,
            "generated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("collections_predict_default_risk_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to predict default risk") from e


@router.post("/collections/strategy")
async def generate_collection_strategy(
    member_history: list[dict],
    _: Any = Depends(get_current_user),
) -> Any:
    """Generate personalized collection strategy for a member."""
    try:
        strategy = await collections_agent.generate_collection_strategy(member_history)
        return {
            "strategy": strategy,
            "created_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("collections_generate_strategy_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to generate collection strategy") from e


@router.post("/collections/predict-success")
async def predict_collection_success(
    member_data: dict,
    _: Any = Depends(get_current_user),
) -> Any:
    """Predict likelihood of successful collection."""
    try:
        result = await collections_agent.predict_collection_success(member_data)
        return {
            "prediction": result,
            "generated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("collections_predict_success_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to predict collection success") from e


# ==================== COMPLIANCE AI ENDPOINTS ====================


@router.post("/compliance/check")
async def check_compliance(
    request: ComplianceCheckRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """Check compliance based on type and data."""
    try:
        if request.compliance_type == "data_protection":
            result = await compliance_agent.check_data_protection_compliance(request.data)
        elif request.compliance_type == "financial":
            result = await compliance_agent.check_financial_compliance(
                request.data.get("financial_records", [])
            )
        elif request.compliance_type == "meeting":
            result = await compliance_agent.check_meeting_compliance(request.data)
        else:
            raise HTTPException(
                status_code=400, detail=f"Unknown compliance type: {request.compliance_type}"
            )
        return {
            "compliance_type": request.compliance_type,
            "result": result,
            "checked_at": datetime.utcnow().isoformat(),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("compliance_check_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to check compliance") from e


@router.post("/compliance/report")
async def generate_compliance_report(
    compliance_data: dict,
    period: str = Query("monthly"),
    _: Any = Depends(get_current_user),
) -> Any:
    """Generate comprehensive compliance report."""
    try:
        report = await compliance_agent.generate_compliance_report(compliance_data, period)
        return {
            "report": report,
            "period": period,
            "generated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("compliance_report_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to generate compliance report") from e


# ==================== RISK AI ENDPOINTS ====================


@router.post("/risk/assess")
async def assess_risk(
    request: RiskAssessRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """Assess risk based on type and data."""
    try:
        if request.risk_type == "payment_default":
            result = await risk_agent.predict_payment_default(request.data)
        elif request.risk_type == "security":
            result = await risk_agent.assess_security_risk(request.data)
        elif request.risk_type == "maintenance":
            result = await risk_agent.predict_maintenance_risk(request.data)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown risk type: {request.risk_type}")
        return {
            "risk_type": request.risk_type,
            "assessment": result,
            "assessed_at": datetime.utcnow().isoformat(),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("risk_assess_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to assess risk") from e


# ==================== FORECAST AI ENDPOINTS ====================


@router.post("/forecast/generate")
async def generate_forecast(
    request: ForecastRequest,
    _: Any = Depends(get_current_user),
) -> Any:
    """Generate forecast based on type and historical data."""
    try:
        if request.forecast_type == "cash_flow":
            result = await forecast_agent.forecast_cash_flow(
                request.historical_data, request.months_ahead
            )
        elif request.forecast_type == "collections":
            result = await forecast_agent.forecast_collections(request.member_data)
        elif request.forecast_type == "member_growth":
            current = request.data.get("current_members", 0) if hasattr(request, "data") else 0
            result = await forecast_agent.forecast_member_growth(
                current, request.historical_data, request.months_ahead
            )
        else:
            raise HTTPException(
                status_code=400, detail=f"Unknown forecast type: {request.forecast_type}"
            )
        return {
            "forecast_type": request.forecast_type,
            "forecast": result,
            "generated_at": datetime.utcnow().isoformat(),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("forecast_generate_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to generate forecast") from e


@router.post("/forecast/cash-flow")
async def forecast_cash_flow(
    historical_data: list[dict],
    months: int = Query(12, ge=1, le=36),
    _: Any = Depends(get_current_user),
) -> Any:
    """Generate cash flow forecast for next N months."""
    try:
        forecast = await forecast_agent.forecast_cash_flow(historical_data, months)
        return {
            "forecast_type": "cash_flow",
            "forecast": forecast,
            "generated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("forecast_cash_flow_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to generate cash flow forecast") from e


@router.post("/forecast/scenarios")
async def generate_scenarios(
    _: Any = Depends(get_current_user),
) -> Any:
    """Generate financial scenarios for planning."""
    try:
        scenarios = await forecast_agent.generate_scenarios()
        return {
            "scenarios": scenarios,
            "generated_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("forecast_generate_scenarios_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to generate scenarios") from e


@router.post("/forecast/variance")
async def analyze_variance(
    actual_revenue: float = Query(...),
    forecast_revenue: float = Query(...),
    actual_expenses: float = Query(...),
    forecast_expenses: float = Query(...),
    _: Any = Depends(get_current_user),
) -> Any:
    """Analyze variance between actual and forecasted results."""
    try:
        revenue_variance = actual_revenue - forecast_revenue
        expense_variance = actual_expenses - forecast_expenses
        return {
            "revenue_variance": {
                "amount": revenue_variance,
                "percentage": (
                    (revenue_variance / forecast_revenue * 100) if forecast_revenue else 0
                ),
            },
            "expense_variance": {
                "amount": expense_variance,
                "percentage": (
                    (expense_variance / forecast_expenses * 100) if forecast_expenses else 0
                ),
            },
            "net_variance": (actual_revenue - actual_expenses)
            - (forecast_revenue - forecast_expenses),
            "analysis_date": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.exception("forecast_analyze_variance_failed", error_type=type(e).__name__)
        raise HTTPException(status_code=400, detail="Failed to analyze variance") from e
