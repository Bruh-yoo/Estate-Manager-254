"""
AI Platform Models - Conversations, messages, findings.

Domain: AI/ML
Tables:
  - ai_conversations: Chat conversation sessions
  - ai_messages: Individual messages within conversations
  - ai_findings: AI-generated insights and risks
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AIConversation(Base):
    """Chat conversation session with EstateGPT."""

    __tablename__ = "ai_conversations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    model_used: Mapped[str] = mapped_column(String(50), default="gpt-4")
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )
    
    # Relationships
    messages: Mapped[List["AIMessage"]] = relationship(
        "AIMessage", back_populates="conversation", cascade="all, delete-orphan"
    )
    findings: Mapped[List["AIFinding"]] = relationship(
        "AIFinding", back_populates="conversation", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<AIConversation {self.id}: {self.title}>"


class AIMessage(Base):
    """Individual message in AI conversation."""

    __tablename__ = "ai_messages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user or assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    
    # Relationships
    conversation: Mapped[AIConversation] = relationship(
        "AIConversation", back_populates="messages"
    )

    def __repr__(self) -> str:
        preview = self.content[:50].replace("\n", " ")
        return f"<AIMessage {self.role}: {preview}...>"


class AIFinding(Base):
    """AI-generated insight, risk, or recommendation."""

    __tablename__ = "ai_findings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    conversation_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ai_conversations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    
    finding_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # risk_assessment, opportunity, anomaly, recommendation, action_item
    
    risk_level: Mapped[str] = mapped_column(String(20), default="medium")
    # critical, high, medium, low
    
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # financial, operational, security, governance, maintenance
    
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommendation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    affected_entity: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    affected_entity_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    
    is_actionable: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )
    
    # Relationships
    conversation: Mapped[Optional[AIConversation]] = relationship(
        "AIConversation", back_populates="findings"
    )

    def __repr__(self) -> str:
        return f"<AIFinding {self.risk_level}: {self.title}>"


class AIModel(Base):
    """AI model configuration and usage tracking."""

    __tablename__ = "ai_models"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    model_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # gpt-4, gpt-3.5-turbo, embedding, etc.
    
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)  # OpenAI, Anthropic, etc.
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    
    max_tokens: Mapped[int] = mapped_column(Integer, default=2000)
    temperature: Mapped[float] = mapped_column(default=0.7)
    top_p: Mapped[float] = mapped_column(default=1.0)
    
    cost_per_1k_tokens: Mapped[Optional[float]] = mapped_column(nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<AIModel {self.name} ({self.provider})>"


class AIUsageLog(Base):
    """Track AI model usage for billing and analytics."""

    __tablename__ = "ai_usage_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    
    user_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    conversation_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ai_conversations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    
    model_id: Mapped[int] = mapped_column(
        ForeignKey("ai_models.id", ondelete="SET NULL"), nullable=True
    )
    
    usage_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # query, completion, embedding, stream, etc.
    
    tokens_input: Mapped[int] = mapped_column(Integer, default=0)
    tokens_output: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    
    estimated_cost: Mapped[Optional[float]] = mapped_column(nullable=True)
    
    latency_ms: Mapped[Optional[int]] = mapped_column(nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )

    def __repr__(self) -> str:
        return f"<AIUsageLog {self.usage_type}: {self.total_tokens} tokens>"
