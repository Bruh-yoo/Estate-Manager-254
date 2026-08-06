"""
Collections Agent for Estate Manager.

This agent handles debt collection, payment reminders, and follow-up
strategies for outstanding member contributions and service charges.
"""

from datetime import datetime, timedelta
from typing import Any

from app.ai.utils import parse_agent_json
from app.core.ai_config import openai_client
from app.core.circuit_breaker import with_circuit_breaker


class CollectionsAgent:
    """
    AI agent for automated debt collection and payment reminders.

    Features:
    - Payment delinquency analysis
    - Automated reminder generation
    - Collection strategy recommendations
    - Escalation path suggestions
    """

    def __init__(self):
        self.system_prompt = """You are a Collections Specialist for Estate Manager.
        Analyze member payment history and generate appropriate follow-up actions.
        Prioritize delinquent accounts and suggest escalation strategies.

        Be professional, culturally sensitive, and compliant with Kenyan laws."""

    @with_circuit_breaker("collections")
    async def analyze_delinquency(
        self,
        overdue_payments: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze overdue payments and categorize delinquency.

        Args:
            overdue_payments: List of overdue payment records

        Returns:
            Delinquency analysis with categories and risk levels
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze these overdue payments and categorize them:
                {overdue_payments}

                Categorize by:
                - Days overdue (30, 60, 90, 120+ days)
                - Risk level (low, medium, high, critical)
                - Recommended action (reminder, call, legal)
                - Priority score (1-10)

                Return JSON with categories and recommendations"""
            },
        ]

        response = await openai_client.chat_completion(messages)

        return await parse_agent_json(
            response,
            {
                "total_overdue": len(overdue_payments),
                "total_amount": sum(p.get("amount", 0) for p in overdue_payments),
                "categories": {
                    "30_days": [],
                    "60_days": [],
                    "90_days": [],
                    "120_plus_days": [],
                },
                "risk_summary": {
                    "low": 0,
                    "medium": 0,
                    "high": 0,
                    "critical": 0,
                },
                "analyzed_at": datetime.utcnow().isoformat(),
            },
        )

    @with_circuit_breaker("collections")
    async def generate_reminder_message(
        self,
        member: dict[str, Any],
        overdue_amount: float,
        due_date: datetime,
    ) -> str:
        """
        Generate a personalized payment reminder message.

        Args:
            member: Member information
            overdue_amount: Amount owed
            due_date: Original due date

        Returns:
            Personalized reminder message
        """
        days_overdue = (datetime.utcnow() - due_date).days

        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Generate a friendly but firm payment reminder for this member:
                Name: {member.get('first_name', '')} {member.get('last_name', '')}
                Unit: {member.get('unit_number', '')}
                Amount Due: KES {overdue_amount:,.2f}
                Days Overdue: {days_overdue}
                Last Payment: {member.get('last_payment_date', 'N/A')}

                Tone: Professional, understanding, but clear about consequences.
                Include: Payment methods, deadline, escalation warning if critical.
                Keep it under 200 words."""
            },
        ]

        return await openai_client.chat_completion(messages)

    @with_circuit_breaker("collections")
    async def generate_collection_strategy(
        self,
        member_history: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Generate a collection strategy for a member.

        Args:
            member_history: Payment history and interaction records

        Returns:
            Collection strategy with timeline and actions
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze this member's payment history and create a collection strategy:
                {member_history}

                Consider:
                - Payment patterns and history
                - Previous interactions
                - Days overdue
                - Total amount owed

                Return strategy with:
                1. Immediate actions (next 7 days)
                2. Short-term plan (next 30 days)
                3. Escalation path
                4. Special considerations"""
            },
        ]

        response = await openai_client.chat_completion(messages)
        parsed = await parse_agent_json(response, {"strategy": response})
        if isinstance(parsed.get("strategy"), str):
            parsed["strategy_text"] = parsed.pop("strategy")
        return parsed

    @with_circuit_breaker("collections")
    async def predict_collection_success(
        self,
        member_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Predict likelihood of successful collection.

        Args:
            member_data: Member demographic and economic data

        Returns:
            Success probability and factors
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Predict collection success likelihood based on this member profile:
                {member_data}

                Analyze:
                - Employment status
                - Payment history consistency
                - Communication responsiveness
                - Property value vs. debt ratio

                Return probability (0-100), risk factors, and recommended approach"""
            },
        ]

        response = await openai_client.chat_completion(messages)
        return await parse_agent_json(
            response,
            {
                "probability": 0,
                "risk_factors": [],
                "recommended_approach": response,
                "assessed_at": datetime.utcnow().isoformat(),
            },
        )


# Global agent instance
collections_agent = CollectionsAgent()


__all__ = ["CollectionsAgent", "collections_agent"]
