"""
Risk AI Agent for Estate Manager.

This agent predicts potential risks and issues in estate management,
including financial defaults, security threats, and operational risks.
"""

from datetime import datetime
from typing import Any, Optional

from backend.app.core.ai_config import openai_client
from backend.app.core.circuit_breaker import with_circuit_breaker


class RiskAgent:
    """
    AI agent for risk prediction and assessment.

    Features:
    - Financial default risk prediction
    - Security threat assessment
    - Operational risk identification
    - Risk scoring and prioritization
    - Mitigation recommendations
    """

    def __init__(self):
        self.system_prompt = """You are a Risk Analyst for Estate Manager.
        Predict potential risks and issues based on estate data patterns.
        Focus on financial defaults, security vulnerabilities, and operational issues.
        
        Provide actionable risk assessments and mitigation strategies."""

    @with_circuit_breaker("risk")
    async def predict_payment_default(
        self,
        member_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Predict likelihood of payment default for a member.

        Args:
            member_data: Member profile and payment history

        Returns:
            Risk assessment with probability and factors
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Assess default risk for this member based on their profile and history:
                
                {member_data}
                
                Analyze:
                - Payment history consistency
                - Days overdue trend
                - Account balance trajectory
                - Communication responsiveness
                - Property value vs. debt ratio
                
                Return JSON with: risk_score (0-100), risk_level (low/medium/high/critical),
                contributing_factors (list), recommended_actions (list), confidence (0-1)""",
            },
        ]

        # Basic risk calculation based on payment patterns
        days_overdue = member_data.get("days_overdue", 0)
        outstanding_balance = member_data.get("outstanding_balance", 0)
        payment_history_score = member_data.get("payment_score", 100)

        # Simple risk scoring algorithm
        risk_score = max(0, 100 - payment_history_score)
        if days_overdue > 90:
            risk_score += 30
        elif days_overdue > 60:
            risk_score += 20
        elif days_overdue > 30:
            risk_score += 10

        if outstanding_balance > 100000:
            risk_score += 20

        risk_score = min(100, risk_score)

        risk_level = "low"
        if risk_score >= 75:
            risk_level = "critical"
        elif risk_score >= 50:
            risk_level = "high"
        elif risk_score >= 25:
            risk_level = "medium"

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "contributing_factors": self._identify_factors(
                days_overdue, outstanding_balance, payment_history_score
            ),
            "recommended_actions": self._get_recommendations(risk_level),
            "confidence": 0.85,
            "assessed_at": datetime.utcnow().isoformat(),
        }

    def _identify_factors(
        self,
        days_overdue: int,
        balance: float,
        payment_score: int,
    ) -> list[str]:
        """Identify risk factors based on metrics."""
        factors = []

        if days_overdue > 90:
            factors.append("Severely delinquent (>90 days overdue)")
        elif days_overdue > 60:
            factors.append("Delinquent (>60 days overdue)")
        elif days_overdue > 30:
            factors.append("At risk (30+ days overdue)")

        if balance > 100000:
            factors.append("High outstanding balance")

        if payment_score < 70:
            factors.append("Poor payment history score")

        return factors if factors else ["No significant risk factors identified"]

    def _get_recommendations(self, risk_level: str) -> list[str]:
        """Get recommendations based on risk level."""
        if risk_level == "critical":
            return [
                "Immediate contact required",
                "Escalate to collections team",
                "Consider legal action preparation",
            ]
        elif risk_level == "high":
            return [
                "Schedule follow-up call within 24 hours",
                "Send formal notice via email/SMS",
                "Review payment plan options",
            ]
        elif risk_level == "medium":
            return [
                "Send friendly reminder",
                "Offer payment arrangement options",
                "Monitor for escalation",
            ]
        return [
            "Continue monitoring",
            "Send monthly statements as normal",
        ]

    @with_circuit_breaker("risk")
    async def assess_security_risk(
        self,
        estate_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Assess overall security risk level for the estate.

        Args:
            estate_data: Estate profile and security metrics

        Returns:
            Security risk assessment
        """
        incidents = estate_data.get("recent_incidents", 0)
        security_staff_count = estate_data.get("security_staff", 0)
        cctv_coverage = estate_data.get("cctv_coverage_pct", 0)
        members_count = estate_data.get("members_count", 0)

        risk_score = incidents * 10  # Each incident adds 10 points
        if security_staff_count < members_count / 50:  # At least 1 guard per 50 members
            risk_score += 20

        if cctv_coverage < 70:
            risk_score += 15

        risk_score = min(100, risk_score)
        risk_level = "high" if risk_score >= 50 else "medium" if risk_score >= 25 else "low"

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "incident_trend": "increasing" if incidents > 3 else "stable",
            "security_coverage": f"{cctv_coverage}% CCTV coverage",
            "staff_ratio": f"{security_staff_count} guards for {members_count} members",
            "recommendations": [
                "Increase patrolling during peak incident hours"
                if incidents > 3
                else "Maintain current security protocols",
                "Consider additional CCTV coverage" if cctv_coverage < 70 else "CCTV coverage adequate",
            ],
            "assessed_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("risk")
    async def predict_maintenance_risk(
        self,
        asset_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Predict maintenance risks for estate assets.

        Args:
            asset_data: Asset inventory and maintenance history

        Returns:
            Maintenance risk assessment
        """
        assets = asset_data.get("assets", [])
        high_risk_assets = [
            a for a in assets
            if a.get("days_since_last_maintenance", 0) > 180
        ]

        risk_score = min(100, len(high_risk_assets) * 5)

        return {
            "risk_score": risk_score,
            "risk_level": "high" if risk_score >= 50 else "medium" if risk_score >= 25 else "low",
            "high_risk_asset_count": len(high_risk_assets),
            "overdue_maintenance": [
                {"asset_id": a.get("id"), "days_overdue": a.get("days_since_last_maintenance")}
                for a in high_risk_assets[:10]
            ],
            "recommendations": [
                "Schedule preventive maintenance for overdue assets",
                "Review maintenance schedules for optimization",
            ],
            "assessed_at": datetime.utcnow().isoformat(),
        }


# Global agent instance
risk_agent = RiskAgent()


__all__ = ["RiskAgent", "risk_agent"]