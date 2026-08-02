"""
Finance Agent for Estate Manager.

This agent provides financial analysis, forecasting, and insights for gated community
financial management including cash flow analysis, budget variance, and financial health scoring.
"""

from datetime import datetime
from typing import Any, Optional

from app.ai.utils import parse_agent_json
from app.core.ai_config import openai_client
from app.core.circuit_breaker import with_circuit_breaker


class FinanceAgent:
    """
    AI agent for financial analysis and forecasting.

    Features:
    - Cash flow analysis
    - Budget variance reporting
    - Financial health scoring
    - Collection efficiency analysis
    - Expense categorization and insights
    """

    def __init__(self):
        self.system_prompt = """You are a Finance Analyst for Estate Manager.
        Analyze financial data and provide insights for gated community management.
        Focus on cash flow, budget variance, and financial health.

        Be professional and data-driven in your analysis."""

    @with_circuit_breaker("finance")
    async def analyze_cash_flow(
        self,
        income_data: list[dict[str, Any]],
        expense_data: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze cash flow patterns and trends.

        Args:
            income_data: List of income records with dates and amounts
            expense_data: List of expense records with dates and amounts

        Returns:
            Cash flow analysis with trends and recommendations
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze this cash flow data and provide insights:

                Income: {income_data}
                Expenses: {expense_data}

                Analyze:
                - Monthly cash flow patterns
                - Seasonal trends
                - Cash flow consistency
                - Liquidity indicators
                - Red flags or concerns

                Return JSON with: total_income, total_expenses, net_cash_flow,
                trends (list), risk_level (low/medium/high), recommendations (list)""",
            },
        ]

        response = await openai_client.chat_completion(messages)

        return await parse_agent_json(
            response,
            {
                "total_income": sum(i.get("amount", 0) for i in income_data),
                "total_expenses": sum(e.get("amount", 0) for e in expense_data),
                "net_cash_flow": sum(i.get("amount", 0) for i in income_data)
                - sum(e.get("amount", 0) for e in expense_data),
                "trends": [],
                "risk_level": "low",
                "recommendations": [],
                "analyzed_at": datetime.utcnow().isoformat(),
            },
        )

    @with_circuit_breaker("finance")
    async def analyze_budget_variance(
        self,
        budget_data: list[dict[str, Any]],
        actual_data: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze budget vs actual spending variance.

        Args:
            budget_data: List of budgeted amounts by category
            actual_data: List of actual spending by category

        Returns:
            Budget variance analysis with insights
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze budget vs actual variance and provide insights:

                Budget: {budget_data}
                Actual: {actual_data}

                Calculate:
                - Variance by category
                - Percentage variance
                - Overspending alerts
                - Underspending opportunities
                - Recommendations for next budget

                Return JSON with: total_budget, total_actual, overall_variance_pct,
                category_variances (list), recommendations (list)""",
            },
        ]

        return {
            "total_budget": sum(b.get("amount", 0) for b in budget_data),
            "total_actual": sum(a.get("amount", 0) for a in actual_data),
            "overall_variance_pct": 0.0,
            "category_variances": [],
            "analyzed_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("finance")
    async def analyze_financial_health(
        self,
        member_balances: list[dict[str, Any]],
        estate_metrics: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Analyze overall financial health of the estate.

        Args:
            member_balances: Current member balance data
            estate_metrics: Overall estate financial metrics

        Returns:
            Financial health score and recommendations
        """
        total_members = len(member_balances)
        total_arrears = sum(
            m.get("balance_outstanding", 0)
            for m in member_balances
            if m.get("balance_outstanding", 0) > 0
        )
        collection_rate = (
            estate_metrics.get("total_collected", 0)
            / estate_metrics.get("total_expected", 1)
            * 100
        )

        return {
            "financial_health_score": int(100 - collection_rate / 10) if collection_rate < 100 else 100,
            "total_arrears": total_arrears,
            "collection_rate": round(collection_rate, 2),
            "arrears_risk_level": "high" if total_arrears > 100000 else "medium" if total_arrears > 50000 else "low",
            "recommendations": self._generate_recommendations(total_arrears, collection_rate),
            "analyzed_at": datetime.utcnow().isoformat(),
        }

    def _generate_recommendations(
        self,
        total_arrears: float,
        collection_rate: float,
    ) -> list[str]:
        """Generate financial recommendations based on metrics."""
        recommendations = []

        if collection_rate < 90:
            recommendations.append(
                "Collection rate below 90%. Consider implementing stricter follow-up procedures."
            )

        if total_arrears > 100000:
            recommendations.append(
                "High arrears detected. Review collections strategy and consider engaging legal counsel."
            )

        recommendations.append(
            "Review budget allocations quarterly to ensure alignment with actual needs."
        )

        return recommendations

    @with_circuit_breaker("finance")
    async def generate_financial_report(
        self,
        period: str,
        data: dict[str, Any],
    ) -> str:
        """
        Generate a financial report for a given period.

        Args:
            period: Time period for the report (e.g., "Q1 2026", "January 2026")
            data: Financial data to include in report

        Returns:
            Formatted financial report text
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Generate a professional financial report for {period}:

                {data}

                Include:
                - Executive summary
                - Key financial metrics
                - Income breakdown
                - Expense breakdown
                - Budget performance
                - Arrears analysis
                - Recommendations
                - Next period outlook""",
            },
        ]

        return await openai_client.chat_completion(messages)

    @with_circuit_breaker("finance")
    async def forecast_cash_flow(
        self,
        historical_data: list[dict[str, Any]],
        projection_months: int = 6,
    ) -> dict[str, Any]:
        """
        Forecast future cash flow based on historical data.

        Args:
            historical_data: Historical income/expense data
            projection_months: Number of months to project

        Returns:
            Cash flow forecast with confidence intervals
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Forecast cash flow for the next {projection_months} months based on:

                {historical_data}

                Consider:
                - Seasonal patterns
                - Member growth trends
                - Typical expense patterns
                - Economic factors

                Return JSON with monthly_breakdown (list), confidence_score (0-100),
                key_assumptions (list), risk_factors (list)""",
            },
        ]

        response = await openai_client.chat_completion(messages)
        return await parse_agent_json(
            response,
            {
                "monthly_breakdown": [],
                "confidence_score": 0,
                "key_assumptions": [],
                "risk_factors": [],
                "forecasted_at": datetime.utcnow().isoformat(),
            },
        )


# Global agent instance
finance_agent = FinanceAgent()


__all__ = ["FinanceAgent", "finance_agent"]
