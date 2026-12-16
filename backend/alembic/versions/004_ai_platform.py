"""
Phase 2 Week 5B - AI Platform Database Schema

Migration ID: 004_ai_platform
Created: 2026-07-20
Description: Add AI platform tables - conversations, messages, findings, model tracking

Tables:
  - ai_conversations: Chat session tracking
  - ai_messages: Individual messages
  - ai_findings: AI-generated insights
  - ai_models: LLM configuration
  - ai_usage_logs: Usage tracking for billing
"""

# revision identifiers, used by Alembic.
revision = "004_ai_platform"
down_revision = "003_finance_module"
branch_labels = None
depends_on = None

import sqlalchemy as sa

from alembic import op


def upgrade() -> None:
    # AI Conversations table
    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("model_used", sa.String(length=50), nullable=False),
        sa.Column("total_tokens", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_conversations_user_id", "ai_conversations", ["user_id"])
    op.create_index("ix_ai_conversations_created_at", "ai_conversations", ["created_at"])

    # AI Messages table
    op.create_table(
        "ai_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("tokens_used", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["ai_conversations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_messages_conversation_id", "ai_messages", ["conversation_id"])
    op.create_index("ix_ai_messages_created_at", "ai_messages", ["created_at"])

    # AI Findings table - Note: ai_findings is created in 001_initial_schema
    # Adding additional columns to the existing ai_findings table
    # Columns already in 001: id, agent_type, severity, title, description,
    # entity_type, entity_id, recommendation, is_resolved, resolved_at, resolved_by, created_at
    op.add_column("ai_findings", sa.Column("conversation_id", sa.Integer(), nullable=True))
    op.add_column("ai_findings", sa.Column("finding_type", sa.String(length=50), nullable=True))
    op.add_column("ai_findings", sa.Column("risk_level", sa.String(length=20), nullable=True))
    op.add_column("ai_findings", sa.Column("category", sa.String(length=50), nullable=True))
    op.add_column("ai_findings", sa.Column("evidence", sa.Text(), nullable=True))
    op.add_column("ai_findings", sa.Column("affected_entity", sa.String(length=255), nullable=True))
    op.add_column("ai_findings", sa.Column("affected_entity_id", sa.Integer(), nullable=True))
    op.add_column("ai_findings", sa.Column("is_actionable", sa.Boolean(), nullable=True))
    op.add_column("ai_findings", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key(
        "fk_ai_findings_conversation_id",
        "ai_findings",
        "ai_conversations",
        ["conversation_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_ai_findings_finding_type", "ai_findings", ["finding_type"])
    op.create_index("ix_ai_findings_category", "ai_findings", ["category"])
    op.create_index("ix_ai_findings_is_actionable", "ai_findings", ["is_actionable"])
    op.create_index("ix_ai_findings_is_resolved", "ai_findings", ["is_resolved"])
    op.create_index("ix_ai_findings_created_at", "ai_findings", ["created_at"])

    # AI Models table
    op.create_table(
        "ai_models",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("model_type", sa.String(length=50), nullable=False),
        sa.Column("version", sa.String(length=50), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("max_tokens", sa.Integer(), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False),
        sa.Column("top_p", sa.Float(), nullable=False),
        sa.Column("cost_per_1k_tokens", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_ai_models_name", "ai_models", ["name"])
    op.create_index("ix_ai_models_is_active", "ai_models", ["is_active"])

    # AI Usage Logs table
    op.create_table(
        "ai_usage_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=True),
        sa.Column("conversation_id", sa.Integer(), nullable=True),
        sa.Column("model_id", sa.Integer(), nullable=True),
        sa.Column("usage_type", sa.String(length=50), nullable=False),
        sa.Column("tokens_input", sa.Integer(), nullable=False),
        sa.Column("tokens_output", sa.Integer(), nullable=False),
        sa.Column("total_tokens", sa.Integer(), nullable=False),
        sa.Column("estimated_cost", sa.Float(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["ai_conversations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["model_id"], ["ai_models.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_usage_logs_user_id", "ai_usage_logs", ["user_id"])
    op.create_index("ix_ai_usage_logs_success", "ai_usage_logs", ["success"])
    op.create_index("ix_ai_usage_logs_created_at", "ai_usage_logs", ["created_at"])


def downgrade() -> None:
    op.drop_table("ai_usage_logs")
    op.drop_table("ai_models")
    op.drop_table("ai_findings")
    op.drop_table("ai_messages")
    op.drop_table("ai_conversations")
