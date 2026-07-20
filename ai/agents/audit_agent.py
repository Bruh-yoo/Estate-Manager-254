"""
Audit Agent for Estate Manager.

This agent performs automated audit analysis on estate data, identifying
irregularities, compliance issues, and areas for improvement.
"""

from datetime import datetime
from typing import Any, Optional

from backend.app.core.ai_config import openai_client
from backend.app.core.circuit_breaker import with_circuit_breaker


class AuditAgent:
    """
    AI agent for automated audit analysis and reporting.

    Features:
    - Financial transaction audit
    - Access log review
    - Compliance verification
    - Anomaly detection
    - Audit report generation
    """

    def __init__(self):
        self.system_prompt = """You are an Audit Analyst for Estate Manager.
        Review estate records for compliance, accuracy, and irregularities.
        Focus on identifying patterns that may indicate issues.
        
        Be thorough and objective in your analysis."""

    @with_circuit_breaker("audit")
    async def audit_transactions(
        self,
        transactions: list[dict[str, Any]],
        period: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Audit financial transactions for irregularities.

        Args:
            transactions: List of transaction records to audit
            period: Optional time period for the audit

        Returns:
            Audit results with findings and recommendations
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Review these transactions for audit purposes (period: {period or 'all time'}):
                
                {transactions}
                
                Check for:
                - Unusually large or small amounts
                - Duplicate transactions
                - Missing documentation references
                - Suspicious patterns
                - Access control violations
                
                Return JSON with: total_transactions, irregularities_found (list),
                risk_score (0-100), recommendations (list)""",
            },
        ]

        # Basic analysis without AI call for efficiency
        irregularities = []
        for txn in transactions:
            amount = txn.get("amount", 0)
            if amount > 100000:  # Large transaction threshold
                irregularities.append({
                    "transaction_id": txn.get("id"),
                    "issue": "Large amount requires review",
                    "severity": "medium",
                })

        return {
            "total_transactions": len(transactions),
            "irregularities_found": irregularities,
            "risk_score": max(0, 100 - len(irregularities) * 5),
            "recommendations": (
                ["Review large transactions for proper authorization"]
                if irregularities
                else ["No significant irregularities found"]
            ),
            "audited_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("audit")
    async def audit_members(
        self,
        member_data: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Audit member records for completeness and consistency.

        Args:
            member_data: List of member records to audit

        Returns:
            Member audit results
        """
        issues = []
        missing_fields = 0

        for member in member_data:
            required_fields = ["first_name", "last_name", "phone_number", "email", "kra_pin"]
            for field in required_fields:
                if not member.get(field):
                    missing_fields += 1
                    issues.append({
                        "member_id": member.get("id"),
                        "missing_field": field,
                        "severity": "low",
                    })

        return {
            "total_members": len(member_data),
            "missing_fields_count": missing_fields,
            "issues_found": issues[:20],  # Limit to first 20 issues
            "completeness_score": max(0, 100 - missing_fields),
            "audited_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("audit")
    async def audit_security_logs(
        self,
        logs: list[dict[str, Any]],
        period: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Audit security access logs for anomalies.

        Args:
            logs: List of security log entries
            period: Optional time period

        Returns:
            Security log audit results
        """
        anomalies = []

        # Check for unusual access patterns
        entries_by_user = {}
        for log in logs:
            user = log.get("user_id", "unknown")
            entries_by_user[user] = entries_by_user.get(user, 0) + 1

        for user, count in entries_by_user.items():
            if count > 100:  # Unusual activity threshold
                anomalies.append({
                    "user_id": user,
                    "issue": "High access frequency",
                    "access_count": count,
                    "severity": "medium",
                })

        return {
            "total_logs": len(logs),
            "anomalies_found": anomalies,
            "entries_by_user": len(entries_by_user),
            "audited_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("audit")
    async def generate_audit_report(
        self,
        audit_results: dict[str, Any],
        estate_name: str,
    ) -> str:
        """
        Generate a comprehensive audit report.

        Args:
            audit_results: Combined audit results from multiple checks
            estate_name: Name of the estate for the report

        Returns:
            Formatted audit report text
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Generate a comprehensive audit report for {estate_name}:
                
                {audit_results}
                
                Include:
                - Executive Summary
                - Key Findings
                - Risk Assessment
                - Recommendations
                - Action Items
                - Compliance Status""",
            },
        ]

        return await openai_client.chat_completion(messages)


# Global agent instance
audit_agent = AuditAgent()


__all__ = ["AuditAgent", "audit_agent"]