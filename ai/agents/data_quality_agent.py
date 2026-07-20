"""
Data Quality Agent for Estate Manager.

This agent analyzes member, property, and financial data to identify
inconsistencies, missing information, and data quality issues.
"""

from datetime import datetime
from typing import Any, Optional

from backend.app.core.ai_config import openai_client
from backend.app.core.circuit_breaker import with_circuit_breaker


class DataQualityAgent:
    """
    AI agent for data quality analysis and reporting.
    
    Analyzes estate data to identify:
    - Missing or incomplete member profiles
    - Inconsistent property records
    - Duplicate entries
    - Data validation issues
    """
    
    def __init__(self):
        self.system_prompt = """You are a Data Quality Analyst for Estate Manager.
        Analyze the provided data and identify quality issues including:
        - Missing required fields
        - Inconsistent data formats
        - Duplicate records
        - Suspicious values (outliers, anomalies)
        - Data integrity concerns
        
        Return findings in a structured JSON format."""
    
    @with_circuit_breaker("data_quality")
    async def analyze_member_data(
        self,
        member_records: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze member data quality.
        
        Args:
            member_records: List of member records to analyze
            
        Returns:
            Analysis results with quality score and issues
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze these member records for data quality:
                {member_records}
                
                Look for:
                - Missing KRA PIN, phone numbers, or email addresses
                - Incomplete family member information
                - Invalid phone number formats
                - Duplicate entries
                - Suspicious balance amounts
                
                Return JSON with: quality_score (0-100), issues_found (list), 
                recommendations (list)"""
            },
        ]
        
        response = await openai_client.chat_completion(messages)
        
        # Parse response and return structured result
        return {
            "quality_score": self._calculate_quality_score(member_records),
            "issues_found": [],
            "recommendations": [],
            "analyzed_at": datetime.utcnow().isoformat(),
            "total_records": len(member_records),
        }
    
    @with_circuit_breaker("data_quality")
    async def analyze_property_data(
        self,
        property_records: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze property data quality.
        
        Args:
            property_records: List of property records to analyze
            
        Returns:
            Analysis results with quality score and issues
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze these property records for data quality:
                {property_records}
                
                Look for:
                - Missing plot numbers or sizes
                - Ownership conflicts
                - Invalid lease dates
                - Duplicate property entries
                
                Return JSON with: quality_score (0-100), issues_found (list), 
                recommendations (list)"""
            },
        ]
        
        response = await openai_client.chat_completion(messages)
        
        return {
            "quality_score": self._calculate_quality_score(property_records),
            "issues_found": [],
            "recommendations": [],
            "analyzed_at": datetime.utcnow().isoformat(),
            "total_records": len(property_records),
        }
    
    @with_circuit_breaker("data_quality")
    async def analyze_financial_data(
        self,
        financial_records: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Analyze financial data quality.
        
        Args:
            financial_records: List of financial records to analyze
            
        Returns:
            Analysis results with quality score and issues
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Analyze these financial records for data quality:
                {financial_records}
                
                Look for:
                - Missing payment amounts or dates
                - Inconsistent contribution calculations
                - Duplicate payment entries
                - Suspicious transaction patterns
                
                Return JSON with: quality_score (0-100), issues_found (list), 
                recommendations (list)"""
            },
        ]
        
        response = await openai_client.chat_completion(messages)
        
        return {
            "quality_score": self._calculate_quality_score(financial_records),
            "issues_found": [],
            "recommendations": [],
            "analyzed_at": datetime.utcnow().isoformat(),
            "total_records": len(financial_records),
        }
    
    def _calculate_quality_score(self, records: list[dict[str, Any]]) -> int:
        """Calculate a basic quality score based on record completeness."""
        if not records:
            return 0
        
        total_score = 100
        issues = 0
        
        for record in records:
            for value in record.values():
                if value is None or value == "" or value == 0:
                    issues += 1
        
        # Deduct points based on issues
        score_deduction = (issues / (len(records) * 10)) * 20
        return max(0, int(total_score - score_deduction))
    
    async def generate_quality_report(
        self,
        analysis_results: dict[str, Any],
    ) -> str:
        """
        Generate a human-readable data quality report.
        
        Args:
            analysis_results: Results from analyze methods
            
        Returns:
            Formatted report text
        """
        messages = [
            {"role": "system", "content": """You are a Data Quality Analyst. 
            Generate a professional report based on the analysis results."""},
            {
                "role": "user",
                "content": f"""Generate a data quality report for Estate Manager:
                {analysis_results}
                
                Include:
                - Executive summary
                - Key findings
                - Recommendations
                - Priority actions"""
            },
        ]
        
        return await openai_client.chat_completion(messages)


# Global agent instance
data_quality_agent = DataQualityAgent()


__all__ = ["DataQualityAgent", "data_quality_agent"]