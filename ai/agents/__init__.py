"""
AI Agents package for Estate Manager.

This package contains specialist AI agents for various estate management functions:
- Data Quality Agent: Data validation and quality analysis
- Collections Agent: Debt collection and payment reminders
- Finance Agent: Financial analysis and forecasting
- Audit Agent: Automated audit and compliance checking
- Security Agent: Security incident analysis
- Compliance Agent: Regulatory compliance monitoring
- Risk Agent: Risk prediction and assessment
- Forecast Agent: Predictive analytics and forecasting
- Knowledge Agent: Knowledge base management
- Meeting Minutes Agent: Meeting transcription and minutes
- Estate Assistant: Conversational AI for estate queries
"""

from .data_quality_agent import DataQualityAgent, data_quality_agent
from .collections_agent import CollectionsAgent, collections_agent
from .finance_agent import FinanceAgent, finance_agent
from .audit_agent import AuditAgent, audit_agent
from .security_agent import SecurityAgent, security_agent
from .compliance_agent import ComplianceAgent, compliance_agent
from .risk_agent import RiskAgent, risk_agent
from .forecast_agent import ForecastAgent, forecast_agent
from .knowledge_agent import KnowledgeAgent, knowledge_agent
from .meeting_minutes_agent import MeetingMinutesAgent, meeting_minutes_agent
from .estate_assistant import EstateAssistantAgent, estate_assistant_agent
from .accounting_agent import AccountingAgent, accounting_agent

__all__ = [
    "DataQualityAgent",
    "data_quality_agent",
    "CollectionsAgent",
    "collections_agent",
    "FinanceAgent",
    "finance_agent",
    "AuditAgent",
    "audit_agent",
    "SecurityAgent",
    "security_agent",
    "ComplianceAgent",
    "compliance_agent",
    "RiskAgent",
    "risk_agent",
    "ForecastAgent",
    "forecast_agent",
    "KnowledgeAgent",
    "knowledge_agent",
    "MeetingMinutesAgent",
    "meeting_minutes_agent",
    "EstateAssistantAgent",
    "estate_assistant_agent",
    "AccountingAgent",
    "accounting_agent",
]