"""Backfill relational estate_id values and enable Postgres RLS tenant policies.

Revision ID: 016_estate_backfill_and_rls
Revises: 015_tenant_isolation_and_audit_chain
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "016_estate_backfill_and_rls"
down_revision: Union[str, None] = "015_tenant_isolation_and_audit_chain"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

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

    # Safe relational backfills where parent already owns estate_id
    if _has_table(bind, "gl_accounts"):
        if _has_table(bind, "transactions") and _has_column(bind, "transactions", "estate_id"):
            op.execute(
                """
                UPDATE transactions t
                SET estate_id = g.estate_id
                FROM gl_accounts g
                WHERE t.gl_account_id = g.id
                  AND t.estate_id IS NULL
                  AND g.estate_id IS NOT NULL
                """
                if bind.dialect.name == "postgresql"
                else """
                UPDATE transactions
                SET estate_id = (
                    SELECT g.estate_id FROM gl_accounts g WHERE g.id = transactions.gl_account_id
                )
                WHERE estate_id IS NULL
                """
            )
        if _has_table(bind, "reconciliations") and _has_column(bind, "reconciliations", "estate_id"):
            op.execute(
                """
                UPDATE reconciliations r
                SET estate_id = g.estate_id
                FROM gl_accounts g
                WHERE r.gl_account_id = g.id
                  AND r.estate_id IS NULL
                  AND g.estate_id IS NOT NULL
                """
                if bind.dialect.name == "postgresql"
                else """
                UPDATE reconciliations
                SET estate_id = (
                    SELECT g.estate_id FROM gl_accounts g WHERE g.id = reconciliations.gl_account_id
                )
                WHERE estate_id IS NULL
                """
            )

    if _has_table(bind, "members"):
        for child_table in ("payments", "contributions"):
            if _has_table(bind, child_table) and _has_column(bind, child_table, "estate_id"):
                op.execute(
                    f"""
                    UPDATE {child_table} c
                    SET estate_id = m.estate_id
                    FROM members m
                    WHERE c.member_id = m.id
                      AND c.estate_id IS NULL
                      AND m.estate_id IS NOT NULL
                    """
                    if bind.dialect.name == "postgresql"
                    else f"""
                    UPDATE {child_table}
                    SET estate_id = (
                        SELECT m.estate_id FROM members m WHERE m.id = {child_table}.member_id
                    )
                    WHERE estate_id IS NULL
                    """
                )

    if bind.dialect.name == "postgresql":
        op.execute(
            """
            CREATE OR REPLACE FUNCTION app_current_estate_id()
            RETURNS integer AS $$
            DECLARE
                raw_val text;
            BEGIN
                raw_val := current_setting('app.current_estate_id', true);
                IF raw_val IS NULL OR raw_val = '' THEN
                    RETURN NULL;
                END IF;
                RETURN raw_val::integer;
            EXCEPTION WHEN invalid_text_representation THEN
                RETURN NULL;
            END;
            $$ LANGUAGE plpgsql STABLE;
            """
        )

        for table in _RLS_TABLES:
            if _has_table(bind, table) and _has_column(bind, table, "estate_id"):
                policy = f"p_{table}_estate_isolation"
                op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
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


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in _RLS_TABLES:
            if _has_table(bind, table):
                policy = f"p_{table}_estate_isolation"
                op.execute(f"DROP POLICY IF EXISTS {policy} ON {table}")
                op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
        op.execute("DROP FUNCTION IF EXISTS app_current_estate_id()")
