"""Harden PostgreSQL RLS policies to fail closed and enforce FORCE ROW LEVEL SECURITY.

Revision ID: 018_harden_rls_fail_closed
Revises: 017_audit_log_estate_id
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "018_harden_rls_fail_closed"
down_revision: str | None = "017_audit_log_estate_id"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_RLS_TABLES = (
    "members",
    "plots",
    "contributions",
    "payments",
    "gl_accounts",
    "transactions",
    "reconciliations",
    "meetings",
    "resolutions",
    "board_roles",
    "cameras",
    "gate_entries",
    "patrol_logs",
    "security_incidents",
    "maintenance_work_orders",
    "maintenance_assets",
    "maintenance_vendors",
    "visitor_registrations",
    "gate_access",
    "communications_messages",
    "communications_templates",
    "audit_logs",
)


def _has_table(bind, table: str) -> bool:
    try:
        return table in sa.inspect(bind).get_table_names()
    except Exception:
        return False


def _has_column(bind, table: str, column: str) -> bool:
    try:
        return any(c.get("name") == column for c in sa.inspect(bind).get_columns(table))
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    op.execute(
        """
        CREATE OR REPLACE FUNCTION app_rls_bypass()
        RETURNS boolean AS $$
        BEGIN
            RETURN COALESCE(current_setting('app.rls_bypass', true), '') = 'on';
        END;
        $$ LANGUAGE plpgsql STABLE;
        """
    )

    for table in _RLS_TABLES:
        if _has_table(bind, table) and _has_column(bind, table, "estate_id"):
            policy = f"p_{table}_estate_isolation"
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
            op.execute(f"DROP POLICY IF EXISTS {policy} ON {table}")
            op.execute(
                f"""
                CREATE POLICY {policy} ON {table}
                USING (
                    app_rls_bypass()
                    OR (
                        app_current_estate_id() IS NOT NULL
                        AND estate_id = app_current_estate_id()
                    )
                )
                WITH CHECK (
                    app_rls_bypass()
                    OR (
                        app_current_estate_id() IS NOT NULL
                        AND estate_id = app_current_estate_id()
                    )
                )
                """
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    for table in _RLS_TABLES:
        if _has_table(bind, table) and _has_column(bind, table, "estate_id"):
            policy = f"p_{table}_estate_isolation"
            op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
            op.execute(f"DROP POLICY IF EXISTS {policy} ON {table}")
            op.execute(
                f"""
                CREATE POLICY {policy} ON {table}
                USING (
                    app_current_estate_id() IS NULL
                    OR estate_id IS NULL
                    OR estate_id = app_current_estate_id()
                )
                WITH CHECK (
                    app_current_estate_id() IS NULL
                    OR estate_id IS NULL
                    OR estate_id = app_current_estate_id()
                )
                """
            )
    op.execute("DROP FUNCTION IF EXISTS app_rls_bypass()")
