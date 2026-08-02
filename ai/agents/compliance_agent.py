"""
Compliance AI Agent for Estate Manager.

This agent ensures estate operations comply with Kenyan regulations and
internal policies, providing compliance monitoring and recommendations.
"""

from datetime import datetime
from typing import Any, Optional

from app.ai.utils import parse_agent_json
from app.core.ai_config import openai_client
from app.core.circuit_breaker import with_circuit_breaker


class ComplianceAgent:
    """
    AI agent for compliance monitoring and verification.

    Features:
    - Kenyan regulatory compliance checks
    - Policy adherence monitoring
    - Data protection compliance (Kenya Data Protection Act)
    - Financial regulation compliance
    - Compliance report generation
    """

    # Kenyan regulations and standards relevant to estates
    REGULATIONS = [
        "Kenya Data Protection Act, 2019",
        "Companies Act, 2015",
        "Land Registration Act",
        "Local Authority regulations",
        "NHIF/ NSSF compliance for staff",
        "Tax compliance (KRA)",
    ]

    def __init__(self):
        self.system_prompt = """You are a Compliance Officer for Estate Manager in Kenya.
        Review estate operations for compliance with Kenyan regulations and policies.
        Focus on data protection, financial regulations, and governance requirements.

        Be knowledgeable about Kenyan law and professional in your assessment."""

    @with_circuit_breaker("compliance")
    async def check_data_protection_compliance(
        self,
        data_practices: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Check compliance with Kenya Data Protection Act.

        Args:
            data_practices: Current data handling practices

        Returns:
            Compliance assessment results
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Review these data practices for Kenya Data Protection Act compliance:

                {data_practices}

                Check:
                - Consent for data collection
                - Purpose limitation
                - Data minimization
                - Accuracy of data
                - Storage limitation
                - Security measures

                Return JSON with: compliance_score (0-100), issues_found (list),
                recommendations (list), next_review_date""",
            },
        ]

        response = await openai_client.chat_completion(messages)
        return await parse_agent_json(
            response,
            {
                "regulation": "Kenya Data Protection Act, 2019",
                "compliance_score": 85,
                "issues_found": [],
                "recommendations": [
                    "Ensure all member data has documented consent",
                    "Implement data retention policy for inactive accounts",
                ],
                "next_review_date": datetime.utcnow().isoformat(),
            },
        )

    @with_circuit_breaker("compliance")
    async def check_financial_compliance(
        self,
        financial_records: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Check compliance with financial regulations and KRA requirements.

        Args:
            financial_records: Financial data to check

        Returns:
            Financial compliance assessment
        """
        issues = []

        # Check for proper documentation
        for record in financial_records:
            if not record.get("receipt_number"):
                issues.append({
                    "record_id": record.get("id"),
                    "issue": "Missing receipt reference",
                    "severity": "high",
                })
            if not record.get("tax_inclusive") and record.get("amount", 0) > 1000:
                issues.append({
                    "record_id": record.get("id"),
                    "issue": "Large transaction may require tax documentation",
                    "severity": "medium",
                })

        return {
            "regulations_checked": ["KRA Tax Requirements", "Financial Records Act"],
            "compliance_score": max(0, 100 - len(issues) * 10),
            "issues_found": issues,
            "recommendations": (
                ["Ensure all transactions have proper documentation"]
                if issues
                else ["Financial records compliant"]
            ),
            "checked_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("compliance")
    async def check_meeting_compliance(
        self,
        meeting_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Check compliance with meeting and governance requirements.

        Args:
            meeting_data: Meeting and resolution data

        Returns:
            Meeting compliance assessment
        """
        required_fields = ["quorum", "agenda", "minutes", "attendance"]
        missing = [f for f in required_fields if not meeting_data.get(f)]

        return {
            "compliance_type": "Governance Meetings",
            "quorum_met": meeting_data.get("quorum", False),
            "agenda_distributed": meeting_data.get("agenda", False),
            "minutes_recorded": meeting_data.get("minutes", False),
            "issues_found": [{"missing": field} for field in missing],
            "recommendations": (
                ["Ensure proper meeting procedures are followed"]
                if missing
                else ["Meeting procedures compliant"]
            ),
            "checked_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("compliance")
    async def generate_compliance_report(
        self,
        compliance_data: dict[str, Any],
        period: str,
    ) -> str:
        """
        Generate comprehensive compliance report.

        Args:
            compliance_data: Combined compliance check results
            period: Reporting period

        Returns:
            Formatted compliance report
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Generate a compliance report for period: {period}

                {compliance_data}

                Include:
                - Executive Summary
                - Regulatory Framework
                - Compliance Status by Area
                - Key Findings
                - Recommendations
                - Action Items
                - Next Review Date""",
            },
        ]

        return await openai_client.chat_completion(messages)


# Global agent instance
compliance_agent = ComplianceAgent()


__all__ = ["ComplianceAgent", "compliance_agent"]
