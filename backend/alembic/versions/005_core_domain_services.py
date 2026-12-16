"""
Phase 2 Week 6-7: Core Domain Services Database Migrations

Migration ID: 005_core_domain_services
Created: 2026-07-20
Description: Security, Governance, Maintenance, Visitor, Communications, Gate Control

Tables:
  - security_alerts, security_responses, security_logs (security_incidents already in 001)
  - governance_meetings, governance_resolutions, governance_votes, governance_minutes
  - maintenance_requests, maintenance_work_orders, maintenance_assets
  - visitor_registrations (visitor_logs already in 001, adding columns)
  - communications_messages, communications_templates
  - gate_access, gate_access_logs
"""

# revision identifiers, used by Alembic.
revision = "005_core_domain_services"
down_revision = "004_ai_platform"
branch_labels = None
depends_on = None

import sqlalchemy as sa

from alembic import op


def upgrade() -> None:
    # ==================== SECURITY TABLES ====================
    # Note: security_incidents already created in 001_initial_schema
    # Columns already in 001: id, camera_id, reported_by, incident_type, severity,
    # description, location, incident_time, resolved_at, status, evidence_urls, created_at, updated_at
    # Adding additional columns to existing security_incidents table
    op.add_column("security_incidents", sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("security_incidents", sa.Column("evidence_count", sa.Integer(), server_default=sa.text("0")))
    op.add_column("security_incidents", sa.Column("witness_count", sa.Integer(), server_default=sa.text("0")))
    op.add_column("security_incidents", sa.Column("assigned_to", sa.UUID(), nullable=True))
    op.add_column("security_incidents", sa.Column("resolution_notes", sa.Text(), nullable=True))
    op.create_foreign_key(
        "fk_security_incidents_assigned_to",
        "security_incidents",
        "users",
        ["assigned_to"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_security_incidents_incident_type", "security_incidents", ["incident_type"])
    op.create_index("ix_security_incidents_severity", "security_incidents", ["severity"])
    op.create_index("ix_security_incidents_status", "security_incidents", ["status"])
    op.create_index("ix_security_incidents_reported_by", "security_incidents", ["reported_by"])
    op.create_index("idx_incident_severity_status", "security_incidents", ["severity", "status"])

    op.create_table(
        "security_alerts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("incident_id", sa.Integer(), nullable=True),
        sa.Column("alert_type", sa.String(length=50), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("triggered_by", sa.String(length=100), nullable=False),
        sa.Column("is_acknowledged", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("acknowledged_by", sa.UUID(), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_escalated", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("escalated_to", sa.UUID(), nullable=True),
        sa.Column("escalation_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["acknowledged_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["escalated_to"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["incident_id"], ["security_incidents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_security_alerts_alert_type", "security_alerts", ["alert_type"])
    op.create_index("ix_security_alerts_priority", "security_alerts", ["priority"])
    op.create_index("ix_security_alerts_is_acknowledged", "security_alerts", ["is_acknowledged"])
    op.create_index("idx_alert_priority_acknowledged", "security_alerts", ["priority", "is_acknowledged"])

    op.create_table(
        "security_responses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("incident_id", sa.Integer(), nullable=False),
        sa.Column("response_type", sa.String(length=50), nullable=False),
        sa.Column("action_taken", sa.Text(), nullable=False),
        sa.Column("taken_by", sa.UUID(), nullable=True),
        sa.Column("is_effective", sa.Boolean(), nullable=True),
        sa.Column("effectiveness_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["incident_id"], ["security_incidents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["taken_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_security_responses_incident_id", "security_responses", ["incident_id"])

    op.create_table(
        "security_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.UUID(), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("changes", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_security_logs_event_type", "security_logs", ["event_type"])
    op.create_index("idx_log_event_date", "security_logs", ["event_type", "created_at"])

    # ==================== GOVERNANCE TABLES ====================

    op.create_table(
        "governance_meetings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("meeting_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("meeting_type", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'scheduled'")),
        sa.Column("scheduled_by", sa.UUID(), nullable=False),
        sa.Column("expected_attendees", sa.Integer(), nullable=True),
        sa.Column("actual_attendees", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["scheduled_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_governance_meetings_meeting_date", "governance_meetings", ["meeting_date"])
    op.create_index("ix_governance_meetings_status", "governance_meetings", ["status"])

    op.create_table(
        "governance_resolutions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("meeting_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'proposed'")),
        sa.Column("proposed_by", sa.UUID(), nullable=False),
        sa.Column("voting_required", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("passed", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["meeting_id"], ["governance_meetings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["proposed_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_governance_resolutions_meeting_id", "governance_resolutions", ["meeting_id"])

    op.create_table(
        "governance_votes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("resolution_id", sa.Integer(), nullable=False),
        sa.Column("voter_id", sa.UUID(), nullable=False),
        sa.Column("vote", sa.String(length=20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["resolution_id"], ["governance_resolutions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["voter_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_governance_votes_resolution_id", "governance_votes", ["resolution_id"])

    op.create_table(
        "governance_minutes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("meeting_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("prepared_by", sa.UUID(), nullable=False),
        sa.Column("approved", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["meeting_id"], ["governance_meetings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["prepared_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_governance_minutes_meeting_id", "governance_minutes", ["meeting_id"])

    # ==================== MAINTENANCE TABLES ====================

    op.create_table(
        "maintenance_requests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("property_id", sa.Integer(), nullable=False),
        sa.Column("issue_type", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default=sa.text("'medium'")),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'open'")),
        sa.Column("requested_by", sa.UUID(), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["requested_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_maintenance_requests_priority", "maintenance_requests", ["priority"])
    op.create_index("ix_maintenance_requests_status", "maintenance_requests", ["status"])

    op.create_table(
        "maintenance_work_orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.Integer(), nullable=False),
        sa.Column("work_order_number", sa.String(length=50), nullable=False),
        sa.Column("assigned_to", sa.Integer(), nullable=False),
        sa.Column("estimated_cost", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("actual_cost", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completion_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'assigned'")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["request_id"], ["maintenance_requests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("work_order_number"),
    )
    op.create_index("ix_maintenance_work_orders_request_id", "maintenance_work_orders", ["request_id"])

    op.create_table(
        "maintenance_assets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("asset_type", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=False),
        sa.Column("purchase_date", sa.Date(), nullable=True),
        sa.Column("warranty_end", sa.Date(), nullable=True),
        sa.Column("last_maintained", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'active'")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_maintenance_assets_status", "maintenance_assets", ["status"])

    # ==================== VISITOR TABLES ====================
    # Note: visitor_logs already created in 001_initial_schema
    # Creating visitor_registrations as a new table

    op.create_table(
        "visitor_registrations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("visitor_name", sa.String(length=255), nullable=False),
        sa.Column("visitor_phone", sa.String(length=20), nullable=True),
        sa.Column("visitor_id_type", sa.String(length=50), nullable=True),
        sa.Column("visitor_id_number", sa.String(length=100), nullable=True),
        sa.Column("purpose", sa.String(length=255), nullable=False),
        sa.Column("host_member_id", sa.UUID(), nullable=False),
        sa.Column("expected_check_in", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expected_check_out", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("registered_by", sa.UUID(), nullable=False),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["host_member_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["registered_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_visitor_registrations_status", "visitor_registrations", ["status"])
    op.create_index("ix_visitor_registrations_expected_check_in", "visitor_registrations", ["expected_check_in"])

    # Add registration_id column to existing visitor_logs table
    op.add_column("visitor_logs", sa.Column("registration_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_visitor_logs_registration_id",
        "visitor_logs",
        "visitor_registrations",
        ["registration_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_visitor_logs_registration_id", "visitor_logs", ["registration_id"])

    # ==================== COMMUNICATIONS TABLES ====================

    op.create_table(
        "communications_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("recipient_id", sa.UUID(), nullable=False),
        sa.Column("sender_id", sa.UUID(), nullable=False),
        sa.Column("message_type", sa.String(length=50), nullable=False),
        sa.Column("channel", sa.String(length=50), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["recipient_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["sender_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_communications_messages_recipient_id", "communications_messages", ["recipient_id"])
    op.create_index("ix_communications_messages_status", "communications_messages", ["status"])

    op.create_table(
        "communications_templates",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("template_type", sa.String(length=50), nullable=False),
        sa.Column("channel", sa.String(length=50), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_communications_templates_template_type", "communications_templates", ["template_type"])

    # ==================== GATE CONTROL TABLES ====================

    op.create_table(
        "gate_access",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("access_type", sa.String(length=50), nullable=False),
        sa.Column("member_id", sa.UUID(), nullable=True),
        sa.Column("visitor_id", sa.Integer(), nullable=True),
        sa.Column("vehicle_plate", sa.String(length=50), nullable=True),
        sa.Column("access_level", sa.String(length=50), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("granted_by", sa.UUID(), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["granted_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["member_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["visitor_id"], ["visitor_registrations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_gate_access_is_active", "gate_access", ["is_active"])
    op.create_index("ix_gate_access_member_id", "gate_access", ["member_id"])

    op.create_table(
        "gate_access_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("access_id", sa.Integer(), nullable=False),
        sa.Column("access_granted", sa.Boolean(), nullable=False),
        sa.Column("reason_denied", sa.String(length=255), nullable=True),
        sa.Column("accessed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["access_id"], ["gate_access.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_gate_access_logs_access_id", "gate_access_logs", ["access_id"])
    op.create_index("ix_gate_access_logs_accessed_at", "gate_access_logs", ["accessed_at"])


def downgrade() -> None:
    # Drop new tables
    op.drop_table("gate_access_logs")
    op.drop_table("gate_access")
    op.drop_table("communications_templates")
    op.drop_table("communications_messages")
    op.drop_index("ix_visitor_logs_registration_id", "visitor_logs")
    op.drop_constraint("fk_visitor_logs_registration_id", "visitor_logs", type_="foreignkey")
    op.drop_column("visitor_logs", "registration_id")
    op.drop_table("visitor_registrations")
    op.drop_table("maintenance_assets")
    op.drop_table("maintenance_work_orders")
    op.drop_table("maintenance_requests")
    op.drop_table("governance_minutes")
    op.drop_table("governance_votes")
    op.drop_table("governance_resolutions")
    op.drop_table("governance_meetings")
    op.drop_table("security_logs")
    op.drop_table("security_responses")
    op.drop_table("security_alerts")
    # Remove added columns from security_incidents
    op.drop_index("idx_incident_severity_status", "security_incidents")
    op.drop_index("ix_security_incidents_reported_by", "security_incidents")
    op.drop_index("ix_security_incidents_status", "security_incidents")
    op.drop_index("ix_security_incidents_severity", "security_incidents")
    op.drop_index("ix_security_incidents_incident_type", "security_incidents")
    op.drop_constraint("fk_security_incidents_assigned_to", "security_incidents", type_="foreignkey")
    op.drop_column("security_incidents", "resolution_notes")
    op.drop_column("security_incidents", "assigned_to")
    op.drop_column("security_incidents", "witness_count")
    op.drop_column("security_incidents", "evidence_count")
    op.drop_column("security_incidents", "occurred_at")
