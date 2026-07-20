"""
Estate Assistant (EstateGPT) Agent for Estate Manager.

This agent provides conversational AI assistance for estate administrators,
handling queries about members, properties, finances, security, and more.
"""

from datetime import datetime
from typing import Any, Optional

from backend.app.core.ai_config import openai_client, ai_settings
from backend.app.core.circuit_breaker import with_circuit_breaker


class EstateAssistantAgent:
    """
    EstateGPT conversational AI assistant for gated community management.
    
    Handles:
    - Natural language queries
    - Member information lookup
    - Financial insights
    - Maintenance requests
    - Security information
    - Report generation
    """
    
    def __init__(self):
        self.system_prompt = """You are EstateGPT, an AI assistant for Estate Manager.
        You help administrators of Kenyan gated communities manage their estates efficiently.
        
        You can answer questions about:
        - Member information and balances
        - Property details and ownership
        - Financial summaries and trends
        - Security incidents and patrols
        - Maintenance requests and work orders
        - Governance meetings and resolutions
        
        Be concise, helpful, and professional. Use Kenyan context where relevant."""
    
    @with_circuit_breaker("estate_assistant")
    async def process_query(
        self,
        query: str,
        context: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """
        Process a natural language query.
        
        Args:
            query: User's question or request
            context: Optional context (estate_id, user_role, etc.)
            
        Returns:
            Response with answer and relevant data
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": query},
        ]
        
        if context:
            messages.insert(1, {
                "role": "system",
                "content": f"Context: {context}",
            })
        
        response = await openai_client.chat_completion(messages)
        
        return {
            "response": response,
            "timestamp": datetime.utcnow().isoformat(),
            "query": query,
        }
    
    @with_circuit_breaker("estate_assistant")
    async def get_dashboard_summary(
        self,
        estate_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Generate a dashboard summary for the estate.
        
        Args:
            estate_data: Summary data about the estate
            
        Returns:
            Formatted dashboard insights
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Generate an executive dashboard summary for this estate:
                {estate_data}
                
                Include:
                - Key metrics (members, occupancy, collection rate)
                - Outstanding issues
                - Upcoming events
                - Financial health indicator
                - Action items"""
            },
        ]
        
        response = await openai_client.chat_completion(messages)
        
        return {
            "summary": response,
            "generated_at": datetime.utcnow().isoformat(),
            "data_points": len(estate_data),
        }
    
    @with_circuit_breaker("estate_assistant")
    async def generate_report(
        self,
        report_type: str,
        data: dict[str, Any],
    ) -> str:
        """
        Generate a report based on data.
        
        Args:
            report_type: Type of report (financial, occupancy, security, etc.)
            data: Data to include in report
            
        Returns:
            Formatted report text
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Generate a {report_type} report based on this data:
                {data}
                
                Include:
                - Executive summary
                - Key findings
                - Trends and analysis
                - Recommendations
                - Action items"""
            },
        ]
        
        return await openai_client.chat_completion(messages)


# Global agent instance
estate_assistant_agent = EstateAssistantAgent()


__all__ = ["EstateAssistantAgent", "estate_assistant_agent"]