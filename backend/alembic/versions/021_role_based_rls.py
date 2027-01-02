"""Replace GUC-based RLS bypass with PostgreSQL role-based authorization.

Revision ID: 021_role_based_rls
Revises: 020_merge_019_security_heads
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "021_role_based_rls"
down_revision: str | None = "020_merge_019_security_heads"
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

    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_roles
                WHERE rolname = 'estate_app_role'
            ) THEN
                CREATE ROLE estate_app_role
                    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_roles
                WHERE rolname = 'estate_superadmin_role'
            ) THEN
                CREATE ROLE estate_superadmin_role
                    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
            END IF;
        END
        $$;
        """)

    op.execute("DROP FUNCTION IF EXISTS public.app_rls_bypass()")

    op.execute("GRANT USAGE ON SCHEMA public TO estate_app_role, estate_superadmin_role")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public "
        "TO estate_app_role, estate_superadmin_role"
    )
    op.execute(
        "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public "
        "TO estate_app_role, estate_superadmin_role"
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES "
        "TO estate_app_role, estate_superadmin_role"
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        "GRANT USAGE, SELECT ON SEQUENCES "
        "TO estate_app_role, estate_superadmin_role"
    )

    for table in _RLS_TABLES:
        if not _has_table(bind, table) or not _has_column(bind, table, "estate_id"):
            continue

        policy = f"p_{table}_estate_isolation"
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"DROP POLICY IF EXISTS {policy} ON {table}")
        op.execute(f"""
            CREATE POLICY {policy} ON {table}
            USING (
                pg_has_role(current_user, 'estate_superadmin_role', 'MEMBER')
                OR (
                    app_current_estate_id() IS NOT NULL
                    AND estate_id = app_current_estate_id()
                )
            )
            WITH CHECK (
                pg_has_role(current_user, 'estate_superadmin_role', 'MEMBER')
                OR (
                    app_current_estate_id() IS NOT NULL
                    AND estate_id = app_current_estate_id()
                )
            )
            """)


def downgrade() -> None:
    """Forward-only security migration: do not restore GUC-based bypass."""
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("""
            DO $$
            BEGIN
                RAISE EXCEPTION '021_role_based_rls is forward-only; GUC bypass cannot be restored';
            END
            $$;
            """)
    else:
        raise RuntimeError("021_role_based_rls is forward-only")
