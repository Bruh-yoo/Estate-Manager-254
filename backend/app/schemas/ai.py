"""
AI API schemas - Chat, conversations, findings.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# Chat Request/Response

class ChatRequest(BaseModel):
    """Chat message request."""
    message: str = Field(..., min_length=1, max_length=5000, description="User message")
    conversation_id: Optional[int] = Field(None, description="Existing conversation ID")
    stream: bool = Field(False, description="Stream response")
    use_rag: bool = Field(True, description="Use RAG for context")


class ChatResponse(BaseModel):
    """Chat message response."""
    conversation_id: int
    user_message: str
    assistant_message: str
    timestamp: datetime
    tokens_used: Optional[int] = None
    
    class Config:
        from_attributes = True


# Conversation Management

class ConversationMessage(BaseModel):
    """Message within conversation."""
    id: int
    role: str  # "user" or "assistant"
    content: str
    tokens_used: Optional[int] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    """Conversation summary."""
    id: int
    title: str
    message_count: int = 0
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ConversationDetailResponse(BaseModel):
    """Full conversation details."""
    id: int
    title: str
    summary: Optional[str] = None
    model_used: str
    total_tokens: int
    messages: List[ConversationMessage] = []
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# AI Findings

class AIFindingCreate(BaseModel):
    """Create AI finding."""
    finding_type: str = Field(..., description="risk_assessment, opportunity, anomaly, etc.")
    category: str = Field(..., description="financial, operational, security, etc.")
    risk_level: str = Field("medium", description="critical, high, medium, low")
    title: str = Field(..., max_length=255)
    description: str
    evidence: Optional[str] = None
    recommendation: Optional[str] = None
    affected_entity: Optional[str] = None
    affected_entity_id: Optional[int] = None


class AIFindingResponse(BaseModel):
    """AI finding response."""
    id: int
    finding_type: str
    category: str
    risk_level: str
    title: str
    description: str
    evidence: Optional[str] = None
    recommendation: Optional[str] = None
    is_actionable: bool
    is_resolved: bool
    resolved_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class AIFindingSummary(BaseModel):
    """Summary of AI findings."""
    total_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    unresolved_count: int
    
    by_category: dict = Field(default_factory=dict)
    by_type: dict = Field(default_factory=dict)


# Context & Configuration

class ContextResponse(BaseModel):
    """User context for AI personalization."""
    user_id: str
    email: str
    roles: List[str]
    is_verified: bool
    conversation_count: int
    last_conversation: Optional[datetime] = None


class AIModelResponse(BaseModel):
    """AI model configuration."""
    id: int
    name: str
    model_type: str
    version: str
    provider: str
    is_active: bool
    max_tokens: int
    temperature: float
    
    class Config:
        from_attributes = True


# Usage & Analytics

class AIUsageResponse(BaseModel):
    """AI usage statistics."""
    user_id: Optional[str] = None
    total_queries: int
    total_tokens: int
    estimated_cost: float
    average_latency_ms: float
    success_rate: float


class AIUsageSummary(BaseModel):
    """Summary of AI platform usage."""
    total_conversations: int
    total_messages: int
    total_findings: int
    active_users: int
    total_tokens_used: int
    total_cost_usd: float
    
    findings_by_risk: dict = Field(default_factory=dict)
    findings_by_category: dict = Field(default_factory=dict)
    top_categories: List[str] = []
    
    most_active_users: int = 10
    average_conversation_length: int


# Error Responses

class AIErrorResponse(BaseModel):
    """Error response from AI operations."""
    error: str
    detail: str
    timestamp: datetime


# Streaming Response

class StreamingResponse(BaseModel):
    """Streaming response chunk."""
    conversation_id: int
    chunk: str
    is_complete: bool = False
    tokens_used: Optional[int] = None
