"""
Forecast AI Agent for Estate Manager.

This agent provides predictive analytics for cash flow, collections,
member growth, and other key estate metrics using historical data.
"""

from datetime import datetime
from typing import Any, Optional

from app.ai.utils import parse_agent_json
from app.core.ai_config import openai_client
from app.core.circuit_breaker import with_circuit_breaker


class ForecastAgent:
    """
    AI agent for predictive forecasting and trend analysis.

    Features:
    - Cash flow forecasting
    - Collection predictions
    - Member growth projections
    - Expense forecasting
    - Seasonal trend analysis
    """

    def __init__(self):
        self.system_prompt = """You are a Forecasting Analyst for Estate Manager.
        Generate predictions based on historical estate data patterns.
        Focus on financial forecasting, member growth, and maintenance needs.

        Provide data-driven forecasts with confidence intervals where possible."""

    @with_circuit_breaker("forecast")
    async def forecast_cash_flow(
        self,
        historical_data: list[dict[str, Any]],
        months_ahead: int = 6,
    ) -> dict[str, Any]:
        """
        Forecast future cash flow based on historical patterns.

        Args:
            historical_data: Historical cash flow data (monthly aggregates)
            months_ahead: Number of months to forecast

        Returns:
            Cash flow forecast with monthly breakdown
        """
        if not historical_data:
            return {
                "forecast": [],
                "confidence_score": 0,
                "note": "No historical data available for forecasting",
                "generated_at": datetime.utcnow().isoformat(),
            }

        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Forecast cash flow for the next {months_ahead} months based on:

                {historical_data}

                Consider:
                - Monthly collection patterns
                - Seasonal trends (e.g., December holidays)
                - Expected member growth
                - Known upcoming expenses
                - Economic factors

                Return JSON with: monthly_forecast (list of dicts with month, amount, confidence),
                total_projected, confidence_score (0-100), assumptions (list)""",
            },
        ]

        response = await openai_client.chat_completion(messages)

        # Calculate average monthly income for baseline fallback
        avg_income = sum(
            d.get("income", 0) for d in historical_data
        ) / len(historical_data)

        forecast = []
        for i in range(months_ahead):
            forecast.append({
                "month": f"Month {i + 1}",
                "projected_income": round(avg_income * 0.95),
                "projected_expenses": round(avg_income * 0.75),
                "net_cash_flow": round(avg_income * 0.20),
                "confidence": 75 - (i * 5),
            })

        return await parse_agent_json(
            response,
            {
                "forecast": forecast,
                "total_projected_income": round(avg_income * 0.95 * months_ahead),
                "total_projected_expenses": round(avg_income * 0.75 * months_ahead),
                "total_projected_net": round(avg_income * 0.20 * months_ahead),
                "confidence_score": 80,
                "assumptions": [
                    "Conservative 5% reduction from average income",
                    "Expense patterns remain consistent",
                    "No major unforeseen expenses",
                ],
                "generated_at": datetime.utcnow().isoformat(),
            },
        )

    @with_circuit_breaker("forecast")
    async def forecast_collections(
        self,
        member_data: list[dict[str, Any]],
        target_month: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Forecast expected collections for a future period.

        Args:
            member_data: Member payment history and current balances
            target_month: Target month for forecast (e.g., "2026-08")

        Returns:
            Collection forecast with risk assessment
        """
        monthly_expected = 0
        at_risk_amount = 0

        for member in member_data:
            expected = member.get("monthly_contribution", 0)
            monthly_expected += expected

            # Assess risk for this member
            if member.get("days_overdue", 0) > 30:
                at_risk_amount += expected * 0.5

        forecast_collection = monthly_expected - at_risk_amount
        collection_rate = (
            (monthly_expected - at_risk_amount) / monthly_expected * 100
            if monthly_expected > 0
            else 0
        )

        return {
            "expected_total": monthly_expected,
            "forecasted_collection": forecast_collection,
            "collection_rate_pct": round(collection_rate, 2),
            "at_risk_amount": at_risk_amount,
            "high_risk_members": sum(1 for m in member_data if m.get("days_overdue", 0) > 60),
            "confidence_score": 85,
            "generated_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("forecast")
    async def forecast_member_growth(
        self,
        current_members: int,
        growth_history: list[dict[str, Any]],
        months_ahead: int = 12,
    ) -> dict[str, Any]:
        """
        Forecast member count growth.

        Args:
            current_members: Current total member count
            growth_history: Historical monthly growth data
            months_ahead: Months to project

        Returns:
            Growth forecast with projections
        """
        if not growth_history:
            avg_growth = 2  # Default assumption
        else:
            avg_growth = sum(
                h.get("new_members", 0) for h in growth_history
            ) / len(growth_history)

        projections = []
        projected_members = current_members

        for i in range(months_ahead):
            projected_members = int(projected_members + avg_growth)
            projections.append({
                "month": i + 1,
                "projected_members": projected_members,
                "new_members": int(avg_growth),
            })

        return {
            "current_members": current_members,
            "projections": projections,
            "year_end_projection": projected_members,
            "growth_rate_pct": round(avg_growth / current_members * 100, 2) if current_members > 0 else 0,
            "confidence_score": 70,
            "generated_at": datetime.utcnow().isoformat(),
        }


# Global agent instance
forecast_agent = ForecastAgent()


__all__ = ["ForecastAgent", "forecast_agent"]
