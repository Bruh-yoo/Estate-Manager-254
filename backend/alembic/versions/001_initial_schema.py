"""
Initial database schema migration.

This migration creates all core tables for the Estate Manager application.
It includes tables for:
- Users and authentication (users, roles, user_roles)
- Member management (members)
- Property management (plots, plot_owners, tenants)
- Financial management (contribution_plans, contributions, payments, mpesa_transactions)
- Service charges (service_charge_plans, service_charges)
- Expenses (expense_categories, expenses)
- Security (cameras, security_incidents, visitor_logs, gate_entries, patrol_logs)
- Governance (meetings, meeting_attendees, resolutions, resolution_votes, board_roles)
- AI and audit (ai_findings, audit_logs)
- Excel import (excel_imports, excel_sheets, excel_cells)

Run with: alembic upgrade head
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Create all tables.
    
    This function creates all database tables in the correct order
    to satisfy foreign key constraints. Each table includes:
    - Primary key
    - Required fields
    - Optional fields
    - Foreign key relationships
    - Default values
    - Timestamps
    """
    
    # =========================================================================
    # Users and Authentication Tables
    # =========================================================================
    
    # Create users table
    # Stores user account information for all system users
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("phone", sa.String(20), unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("is_verified", sa.Boolean, server_default=sa.text("false")),
        sa.Column("mfa_enabled", sa.Boolean, server_default=sa.text("false")),
        sa.Column("mfa_secret", sa.String(255)),
        sa.Column("last_login", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create roles table
    # Defines roles for RBAC (Role-Based Access Control)
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(50), nullable=False, unique=True),
        sa.Column("description", sa.String(500)),
        sa.Column("permissions", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb")),
        sa.Column("is_system_role", sa.Boolean, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create user_roles table
    # Many-to-many relationship between users and roles
    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("role_id", sa.Integer, sa.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("assigned_by", sa.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("assigned_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # =========================================================================
    # Member and Property Tables
    # =========================================================================
    
    # Create members table
    # Extends users with estate-specific information
    op.create_table(
        "members",
        sa.Column("id", sa.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("member_number", sa.String(50), nullable=False, unique=True),
        sa.Column("id_number", sa.String(50)),
        sa.Column("kra_pin", sa.String(50)),
        sa.Column("address", sa.Text),
        sa.Column("emergency_contact", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("family_members", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("vehicles", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("membership_start", sa.Date),
        sa.Column("membership_end", sa.Date),
        sa.Column("status", sa.String(20), server_default=sa.text("'active'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create plots table
    # Represents properties in the estate
    op.create_table(
        "plots",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("plot_number", sa.String(50), nullable=False, unique=True),
        sa.Column("block", sa.String(50)),
        sa.Column("size_sq_m", sa.Numeric(10, 2)),
        sa.Column("size_sq_f", sa.Numeric(10, 2)),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("type", sa.String(50)),
        sa.Column("status", sa.String(50), server_default=sa.text("'available'")),
        sa.Column("coordinates", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("amenities", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create plot_owners table
    # Many-to-many relationship between plots and members
    op.create_table(
        "plot_owners",
        sa.Column("plot_id", sa.Integer, sa.ForeignKey("plots.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("ownership_type", sa.String(50), server_default=sa.text("'owner'")),
        sa.Column("share_percentage", sa.Numeric(5, 2), server_default=sa.text("100.00")),
        sa.Column("is_primary", sa.Boolean, server_default=sa.text("false")),
        sa.Column("start_date", sa.Date),
        sa.Column("end_date", sa.Date),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create tenants table
    # Records tenants for rental properties
    op.create_table(
        "tenants",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id", ondelete="CASCADE")),
        sa.Column("plot_id", sa.Integer, sa.ForeignKey("plots.id", ondelete="CASCADE")),
        sa.Column("lease_start", sa.Date, nullable=False),
        sa.Column("lease_end", sa.Date),
        sa.Column("rent_amount", sa.Numeric(12, 2)),
        sa.Column("deposit_amount", sa.Numeric(12, 2)),
        sa.Column("status", sa.String(20), server_default=sa.text("'active'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # =========================================================================
    # Financial Tables
    # =========================================================================
    
    # Create contribution_plans table
    # Templates for different contribution types
    op.create_table(
        "contribution_plans",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("contribution_type", sa.String(50), nullable=False),
        sa.Column("base_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("discount_rate", sa.Numeric(5, 4), server_default=sa.text("0")),
        sa.Column("penalty_rate", sa.Numeric(5, 4), server_default=sa.text("0")),
        sa.Column("penalty_cap", sa.Numeric(12, 2), server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create contributions table
    # Individual contribution records for members
    op.create_table(
        "contributions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("plan_id", sa.Integer, sa.ForeignKey("contribution_plans.id")),
        sa.Column("plot_id", sa.Integer, sa.ForeignKey("plots.id")),
        sa.Column("member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id")),
        sa.Column("due_date", sa.Date, nullable=False),
        sa.Column("amount_due", sa.Numeric(12, 2), nullable=False),
        sa.Column("amount_paid", sa.Numeric(12, 2), server_default=sa.text("0")),
        sa.Column("penalty_applied", sa.Numeric(12, 2), server_default=sa.text("0")),
        sa.Column("carry_forward", sa.Numeric(12, 2), server_default=sa.text("0")),
        sa.Column("status", sa.String(20), server_default=sa.text("'pending'")),
        sa.Column("reference_number", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create payments table
    # Records of payments made by members
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id")),
        sa.Column("contribution_id", sa.Integer, sa.ForeignKey("contributions.id")),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_date", sa.Date, nullable=False),
        sa.Column("payment_method", sa.String(50), nullable=False),
        sa.Column("reference", sa.String(100)),
        sa.Column("mpesa_transaction_id", sa.String(100)),
        sa.Column("status", sa.String(20), server_default=sa.text("'completed'")),
        sa.Column("receipt_url", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create mpesa_transactions table
    # M-PESA payment transaction records
    op.create_table(
        "mpesa_transactions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("transaction_id", sa.String(100), nullable=False, unique=True),
        sa.Column("payment_id", sa.Integer, sa.ForeignKey("payments.id")),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("phone_number", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("merchant_request_id", sa.String(100)),
        sa.Column("checkout_request_id", sa.String(100)),
        sa.Column("result_code", sa.Integer),
        sa.Column("result_description", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create service_charge_plans table
    # Templates for service charge billing
    op.create_table(
        "service_charge_plans",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("base_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("rate_per_sq_m", sa.Numeric(10, 4), server_default=sa.text("0")),
        sa.Column("effective_from", sa.Date, nullable=False),
        sa.Column("effective_to", sa.Date),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create service_charges table
    # Service charge billing records
    op.create_table(
        "service_charges",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("plan_id", sa.Integer, sa.ForeignKey("service_charge_plans.id")),
        sa.Column("plot_id", sa.Integer, sa.ForeignKey("plots.id")),
        sa.Column("billing_period", sa.Date, nullable=False),
        sa.Column("amount_due", sa.Numeric(12, 2), nullable=False),
        sa.Column("amount_paid", sa.Numeric(12, 2), server_default=sa.text("0")),
        sa.Column("carry_forward", sa.Numeric(12, 2), server_default=sa.text("0")),
        sa.Column("status", sa.String(20), server_default=sa.text("'pending'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create expense_categories table
    # Categories for classifying expenses
    op.create_table(
        "expense_categories",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("code", sa.String(20), nullable=False, unique=True),
        sa.Column("description", sa.String(500)),
        sa.Column("budgeted_amount", sa.Numeric(12, 2)),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create expenses table
    # Individual expense records
    op.create_table(
        "expenses",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("category_id", sa.Integer, sa.ForeignKey("expense_categories.id")),
        sa.Column("vendor_name", sa.String(255)),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("expense_date", sa.Date, nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("receipt_url", sa.String(500)),
        sa.Column("status", sa.String(20), server_default=sa.text("'pending'")),
        sa.Column("approved_by", sa.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # =========================================================================
    # Security Tables
    # =========================================================================
    
    # Create cameras table
    # CCTV camera records
    op.create_table(
        "cameras",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("location", sa.String(255), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("rtsp_url", sa.String(500)),
        sa.Column("onvif_url", sa.String(500)),
        sa.Column("status", sa.String(20), server_default=sa.text("'active'")),
        sa.Column("is_ptz", sa.Boolean, server_default=sa.text("false")),
        sa.Column("capabilities", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create security_incidents table
    # Security incident reports
    op.create_table(
        "security_incidents",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("camera_id", sa.Integer, sa.ForeignKey("cameras.id")),
        sa.Column("reported_by", sa.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("incident_type", sa.String(50), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("location", sa.String(255)),
        sa.Column("incident_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(20), server_default=sa.text("'open'")),
        sa.Column("evidence_urls", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create visitor_logs table
    # Visitor check-in/check-out records
    op.create_table(
        "visitor_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("visitor_name", sa.String(255), nullable=False),
        sa.Column("visitor_phone", sa.String(20)),
        sa.Column("visitor_id_number", sa.String(50)),
        sa.Column("host_member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id")),
        sa.Column("host_name", sa.String(255)),
        sa.Column("check_in", sa.DateTime(timezone=True), nullable=False),
        sa.Column("check_out", sa.DateTime(timezone=True)),
        sa.Column("vehicle_number", sa.String(50)),
        sa.Column("purpose", sa.String(500)),
        sa.Column("status", sa.String(20), server_default=sa.text("'checked_in'")),
        sa.Column("qr_code", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create gate_entries table
    # Gate access records
    op.create_table(
        "gate_entries",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id")),
        sa.Column("vehicle_number", sa.String(50)),
        sa.Column("entry_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exit_time", sa.DateTime(timezone=True)),
        sa.Column("is_inbound", sa.Boolean, nullable=False),
        sa.Column("method", sa.String(50)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create patrol_logs table
    # Security guard patrol records
    op.create_table(
        "patrol_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("guard_id", sa.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("route_name", sa.String(100)),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True)),
        sa.Column("checkpoints", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("status", sa.String(20), server_default=sa.text("'in_progress'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # =========================================================================
    # Governance Tables
    # =========================================================================
    
    # Create meetings table
    # Meeting records
    op.create_table(
        "meetings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("meeting_type", sa.String(50), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("location", sa.String(255)),
        sa.Column("agenda", sa.String(1000)),
        sa.Column("minutes_url", sa.String(500)),
        sa.Column("status", sa.String(20), server_default=sa.text("'scheduled'")),
        sa.Column("created_by", sa.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create meeting_attendees table
    # Meeting attendance records
    op.create_table(
        "meeting_attendees",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("meeting_id", sa.Integer, sa.ForeignKey("meetings.id", ondelete="CASCADE")),
        sa.Column("member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id")),
        sa.Column("status", sa.String(20), server_default=sa.text("'invited'")),
        sa.Column("attended_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create resolutions table
    # Meeting resolutions
    op.create_table(
        "resolutions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("meeting_id", sa.Integer, sa.ForeignKey("meetings.id")),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.String(1000)),
        sa.Column("resolution_type", sa.String(50)),
        sa.Column("status", sa.String(20), server_default=sa.text("'proposed'")),
        sa.Column("votes_for", sa.Integer, server_default=sa.text("0")),
        sa.Column("votes_against", sa.Integer, server_default=sa.text("0")),
        sa.Column("votes_abstain", sa.Integer, server_default=sa.text("0")),
        sa.Column("required_majority", sa.String(20), server_default=sa.text("'simple'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create resolution_votes table
    # Member votes on resolutions
    op.create_table(
        "resolution_votes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("resolution_id", sa.Integer, sa.ForeignKey("resolutions.id", ondelete="CASCADE")),
        sa.Column("member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id")),
        sa.Column("vote", sa.String(20), nullable=False),
        sa.Column("voted_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("resolution_id", "member_id", name="uq_resolution_vote"),
    )
    
    # Create board_roles table
    # Board member positions
    op.create_table(
        "board_roles",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("member_id", sa.UUID(as_uuid=True), sa.ForeignKey("members.id", ondelete="CASCADE")),
        sa.Column("role_name", sa.String(50), nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("permissions", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # =========================================================================
    # AI and Audit Tables
    # =========================================================================
    
    # Create ai_findings table
    # AI agent findings and recommendations
    op.create_table(
        "ai_findings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("agent_type", sa.String(50), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.String(1000)),
        sa.Column("entity_type", sa.String(50)),
        sa.Column("entity_id", sa.String(100)),
        sa.Column("recommendation", sa.String(1000)),
        sa.Column("is_resolved", sa.Boolean, server_default=sa.text("false")),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("resolved_by", sa.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create audit_logs table
    # Audit trail of all system actions
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(50)),
        sa.Column("resource_id", sa.String(100)),
        sa.Column("old_values", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("new_values", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("ip_address", sa.String(45)),
        sa.Column("user_agent", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # =========================================================================
    # Excel Import Tables
    # =========================================================================
    
    # Create excel_imports table
    # Excel file import records
    op.create_table(
        "excel_imports",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("file_size", sa.Integer),
        sa.Column("sheet_count", sa.Integer),
        sa.Column("row_count", sa.Integer),
        sa.Column("status", sa.String(20), server_default=sa.text("'processing'")),
        sa.Column("error_message", sa.String(500)),
        sa.Column("imported_by", sa.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("imported_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
    )
    
    # Create excel_sheets table
    # Individual sheets within an Excel file
    op.create_table(
        "excel_sheets",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("import_id", sa.Integer, sa.ForeignKey("excel_imports.id", ondelete="CASCADE")),
        sa.Column("sheet_name", sa.String(255), nullable=False),
        sa.Column("sheet_index", sa.Integer),
        sa.Column("row_count", sa.Integer),
        sa.Column("column_count", sa.Integer),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # Create excel_cells table
    # Individual cells within an Excel sheet
    op.create_table(
        "excel_cells",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("sheet_id", sa.Integer, sa.ForeignKey("excel_sheets.id", ondelete="CASCADE")),
        sa.Column("row_number", sa.Integer),
        sa.Column("column_number", sa.Integer),
        sa.Column("cell_address", sa.String(10)),
        sa.Column("value", sa.String(1000)),
        sa.Column("formula", sa.String(500)),
        sa.Column("data_type", sa.String(50)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    
    # =========================================================================
    # Indexes
    # =========================================================================
    
    # Create indexes for frequently queried columns
    # This improves query performance for common operations
    
    # User indexes
    op.create_index("idx_users_email", "users", ["email"])
    op.create_index("idx_users_phone", "users", ["phone"])
    op.create_index("idx_user_roles_user_id", "user_roles", ["user_id"])
    op.create_index("idx_user_roles_role_id", "user_roles", ["role_id"])
    
    # Member indexes
    op.create_index("idx_members_member_number", "members", ["member_number"])
    
    # Plot indexes
    op.create_index("idx_plots_plot_number", "plots", ["plot_number"])
    op.create_index("idx_plot_owners_plot_id", "plot_owners", ["plot_id"])
    op.create_index("idx_plot_owners_member_id", "plot_owners", ["member_id"])
    
    # Contribution indexes
    op.create_index("idx_contributions_plot_id", "contributions", ["plot_id"])
    op.create_index("idx_contributions_member_id", "contributions", ["member_id"])
    op.create_index("idx_contributions_due_date", "contributions", ["due_date"])
    
    # Payment indexes
    op.create_index("idx_payments_member_id", "payments", ["member_id"])
    op.create_index("idx_payments_payment_date", "payments", ["payment_date"])
    
    # M-PESA indexes
    op.create_index("idx_mpesa_transaction_id", "mpesa_transactions", ["transaction_id"])
    
    # Service charge indexes
    op.create_index("idx_service_charges_plot_id", "service_charges", ["plot_id"])
    op.create_index("idx_service_charges_billing_period", "service_charges", ["billing_period"])
    
    # Expense indexes
    op.create_index("idx_expenses_category_id", "expenses", ["category_id"])
    op.create_index("idx_expenses_expense_date", "expenses", ["expense_date"])
    
    # Security indexes
    op.create_index("idx_cameras_location", "cameras", ["location"])
    op.create_index("idx_security_incidents_camera_id", "security_incidents", ["camera_id"])
    op.create_index("idx_security_incidents_incident_time", "security_incidents", ["incident_time"])
    op.create_index("idx_visitor_logs_check_in", "visitor_logs", ["check_in"])
    op.create_index("idx_visitor_logs_host_member_id", "visitor_logs", ["host_member_id"])
    op.create_index("idx_gate_entries_entry_time", "gate_entries", ["entry_time"])
    op.create_index("idx_patrol_logs_guard_id", "patrol_logs", ["guard_id"])
    
    # Governance indexes
    op.create_index("idx_meetings_scheduled_at", "meetings", ["scheduled_at"])
    op.create_index("idx_meetings_status", "meetings", ["status"])
    op.create_index("idx_resolutions_meeting_id", "resolutions", ["meeting_id"])
    op.create_index("idx_resolutions_status", "resolutions", ["status"])
    op.create_index("idx_resolution_votes_resolution_id", "resolution_votes", ["resolution_id"])
    
    # AI/Audit indexes
    op.create_index("idx_ai_findings_agent_type", "ai_findings", ["agent_type"])
    op.create_index("idx_ai_findings_severity", "ai_findings", ["severity"])
    op.create_index("idx_audit_logs_user_id", "audit_logs", ["user_id"])
    op.create_index("idx_audit_logs_action", "audit_logs", ["action"])
    op.create_index("idx_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("idx_excel_imports_status", "excel_imports", ["status"])


def downgrade() -> None:
    """
    Drop all tables in reverse order.
    
    This function drops all tables to revert the migration.
    Tables are dropped in reverse order to satisfy foreign key constraints.
    """
    
    # Drop tables in reverse order of creation
    op.drop_table("excel_cells")
    op.drop_table("excel_sheets")
    op.drop_table("excel_imports")
    op.drop_table("audit_logs")
    op.drop_table("ai_findings")
    op.drop_table("board_roles")
    op.drop_table("resolution_votes")
    op.drop_table("resolutions")
    op.drop_table("meeting_attendees")
    op.drop_table("meetings")
    op.drop_table("patrol_logs")
    op.drop_table("gate_entries")
    op.drop_table("visitor_logs")
    op.drop_table("security_incidents")
    op.drop_table("cameras")
    op.drop_table("expenses")
    op.drop_table("expense_categories")
    op.drop_table("service_charges")
    op.drop_table("service_charge_plans")
    op.drop_table("mpesa_transactions")
    op.drop_table("payments")
    op.drop_table("contributions")
    op.drop_table("contribution_plans")
    op.drop_table("tenants")
    op.drop_table("plot_owners")
    op.drop_table("plots")
    op.drop_table("members")
    op.drop_table("user_roles")
    op.drop_table("roles")
    op.drop_table("users")