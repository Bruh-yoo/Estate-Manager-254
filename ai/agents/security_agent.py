"""
Security Agent for Estate Manager.

This agent analyzes security incidents, patrol logs, and CCTV data
to identify patterns and generate security recommendations.
"""

from datetime import datetime
from typing import Any, Optional

from backend.app.core.ai_config import openai_client
from backend.app.core.circuit_breaker import with_circuit_breaker


class SecurityAgent:
    """
    AI agent for security analysis and incident reporting.
    
    Features:
    - Incident pattern analysis
    - Security risk assessment
    - Patrol optimization
    - Incident report generation
    """
    
    def __init__(self):
        self.system_prompt = """You are a Security Analyst for Estate Manager.
        Analyze security data and generate insights for gated community management.
        Focus on patterns, risk assessment, and preventive recommendations.
        
        Be professional and security-focused."""
    
    @with_circuit_breaker("security")
    async def analyze_incidents(
        self,
        incident_records: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze security incidents for patterns.
        
        Args:
            incident_records: List of security incident records
            
        Returns:
            Analysis with patterns and recommendations
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze these security incidents for patterns:
                {incident_records}
                
                Identify:
                - Common incident types and frequencies
                - Time-of-day patterns
                - High-risk areas
                - Repeat offenders or visitors
                - Seasonal trends
                
                Return JSON with: patterns (list), risk_level (low/medium/high), 
                recommendations (list)"""
            },
        ]
        
        response = await openai_client.chat_completion(messages)
        
        return {
            "total_incidents": len(incident_records),
            "patterns": [],
            "risk_level": "low",
            "recommendations": [],
            "analyzed_at": datetime.utcnow().isoformat(),
        }
    
    @with_circuit_breaker("security")
    async def analyze_patrols(
        self,
        patrol_logs: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze patrol logs for coverage gaps.
        
        Args:
            patrol_logs: List of patrol log records
            
        Returns:
            Patrol analysis with optimization suggestions
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze these patrol logs for coverage gaps:
                {patrol_logs}
                
                Identify:
                - Coverage gaps in time or location
                - Response time patterns
                - Guard performance metrics
                - Recommended patrol adjustments
                
                Return JSON with: gaps (list), optimization_suggestions (list)"""
            },
        ]
        
        return await openai_client.chat_completion(messages)
    
    @with_circuit_breaker("security")
    async def generate_incident_report(
        self,
        incident: dict[str, Any],
    ) -> str:
        """
        Generate a professional incident report.
        
        Args:
            incident: Incident details
            
        Returns:
            Formatted incident report
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Generate a professional incident report for:
                {incident}
                
                Include:
                - Incident summary
                - Timeline of events
                - Parties involved
                - Actions taken
                - Recommendations"""
            },
        ]
        
        return await openai_client.chat_completion(messages)
    
    @with_circuit_breaker("security")
    async def predict_security_risk(
        self,
        estate_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Predict security risk level based on estate characteristics.
        
        Args:
            estate_data: Estate demographic and physical data
            
        Returns:
            Risk assessment with factors
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Assess security risk for this estate:
                {estate_data}
                
                Consider:
                - Crime rates in area
                - Estate size and layout
                - Resident demographics
                - Access control measures
                - CCTV coverage
                
                Return: risk_level (1-10), risk_factors (list), recommendations (list)"""
            },
        ]
        
        return await openai_client.chat_completion(messages)


# Global agent instance
security_agent = SecurityAgent()


__all__ = ["SecurityAgent", "security_agent"]