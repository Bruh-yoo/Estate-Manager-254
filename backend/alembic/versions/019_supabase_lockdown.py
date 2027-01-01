"""Lock down Supabase PostgREST roles, pin RLS function search_path, and optimize RLS initPlans.

Revision ID: 019_supabase_lockdown
Revises: 018_harden_rls_fail_closed
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "019_supabase_lockdown"
down_revision: str | None = "018_harden_rls_fail_closed"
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

    # 1. On Supabase, revoke PostgREST anon/authenticated privileges on backend-owned
    #    public schema objects and block public execution of rls_auto_enable().
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
                REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon;
                REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM anon;
                REVOKE ALL ON ALL ROUTINES IN SCHEMA public FROM anon;
                ALTER DEFAULT PRIVILEGES IN SCHEMA public
                    REVOKE ALL ON TABLES FROM anon;
                ALTER DEFAULT PRIVILEGES IN SCHEMA public
                    REVOKE ALL ON SEQUENCES FROM anon;
                ALTER DEFAULT PRIVILEGES IN SCHEMA public
                    REVOKE ALL ON ROUTINES FROM anon;
            END IF;

            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
                REVOKE ALL ON ALL TABLES IN SCHEMA public FROM authenticated;
                REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM authenticated;
                REVOKE ALL ON ALL ROUTINES IN SCHEMA public FROM authenticated;
                ALTER DEFAULT PRIVILEGES IN SCHEMA public
                    REVOKE ALL ON TABLES FROM authenticated;
                ALTER DEFAULT PRIVILEGES IN SCHEMA public
                    REVOKE ALL ON SEQUENCES FROM authenticated;
                ALTER DEFAULT PRIVILEGES IN SCHEMA public
                    REVOKE ALL ON ROUTINES FROM authenticated;
            END IF;

            IF to_regprocedure('public.rls_auto_enable()') IS NOT NULL THEN
                REVOKE ALL ON FUNCTION public.rls_auto_enable() FROM PUBLIC;
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
                    REVOKE ALL ON FUNCTION public.rls_auto_enable() FROM anon;
                END IF;
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
                    REVOKE ALL ON FUNCTION public.rls_auto_enable() FROM authenticated;
                END IF;
            END IF;

            IF to_regprocedure('public.app_current_estate_id()') IS NOT NULL THEN
                ALTER FUNCTION public.app_current_estate_id()
                    SET search_path = public, pg_temp;
            END IF;

            IF to_regprocedure('public.app_rls_bypass()') IS NOT NULL THEN
                ALTER FUNCTION public.app_rls_bypass()
                    SET search_path = public, pg_temp;
            END IF;
        END
        $$;
        """)

    # 2. Wrap RLS helper function calls in SELECT so Postgres evaluates them once
    #    per statement (initPlan caching) rather than per row.
    for table in _RLS_TABLES:
        if _has_table(bind, table) and _has_column(bind, table, "estate_id"):
            policy = f"p_{table}_estate_isolation"
            op.execute(f"DROP POLICY IF EXISTS {policy} ON {table}")
            op.execute(f"""
                CREATE POLICY {policy} ON {table}
                USING (
                    (SELECT app_rls_bypass())
                    OR (
                        (SELECT app_current_estate_id()) IS NOT NULL
                        AND estate_id = (SELECT app_current_estate_id())
                    )
                )
                WITH CHECK (
                    (SELECT app_rls_bypass())
                    OR (
                        (SELECT app_current_estate_id()) IS NOT NULL
                        AND estate_id = (SELECT app_current_estate_id())
                    )
                )
                """)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    for table in _RLS_TABLES:
        if _has_table(bind, table) and _has_column(bind, table, "estate_id"):
            policy = f"p_{table}_estate_isolation"
            op.execute(f"DROP POLICY IF EXISTS {policy} ON {table}")
            op.execute(f"""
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
                """)
