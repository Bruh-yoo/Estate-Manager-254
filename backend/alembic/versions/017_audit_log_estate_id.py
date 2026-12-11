"""Add tenant estate_id and RLS isolation policy to audit_logs.

Revision ID: 017_audit_log_estate_id
Revises: 016_estate_backfill_and_rls
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "017_audit_log_estate_id"
down_revision: Union[str, None] = "016_estate_backfill_and_rls"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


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
    if not _has_table(bind, "audit_logs"):
        return

    if not _has_column(bind, "audit_logs", "estate_id"):
        op.add_column(
            "audit_logs",
            sa.Column("estate_id", sa.Integer(), nullable=True),
        )
        op.create_index("ix_audit_logs_estate_id", "audit_logs", ["estate_id"])
        if _has_table(bind, "estates") and bind.dialect.name == "postgresql":
            op.create_foreign_key(
                "fk_audit_logs_estate_id_estates",
                "audit_logs",
                "estates",
                ["estate_id"],
                ["id"],
                ondelete="SET NULL",
            )

    if _has_table(bind, "users") and _has_column(bind, "users", "estate_id"):
        op.execute(
            """
            UPDATE audit_logs a
            SET estate_id = u.estate_id
            FROM users u
            WHERE a.user_id = u.id
              AND a.estate_id IS NULL
              AND u.estate_id IS NOT NULL
            """
            if bind.dialect.name == "postgresql"
            else """
            UPDATE audit_logs
            SET estate_id = (
                SELECT u.estate_id FROM users u WHERE u.id = audit_logs.user_id
            )
            WHERE estate_id IS NULL
            """
        )

    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY")
        op.execute("DROP POLICY IF EXISTS p_audit_logs_estate_isolation ON audit_logs")
        op.execute("""
            CREATE POLICY p_audit_logs_estate_isolation ON audit_logs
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
            """)


def downgrade() -> None:
    bind = op.get_bind()
    if not _has_table(bind, "audit_logs"):
        return

    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS p_audit_logs_estate_isolation ON audit_logs")
        op.execute("ALTER TABLE audit_logs DISABLE ROW LEVEL SECURITY")
        op.execute(
            "ALTER TABLE audit_logs DROP CONSTRAINT IF EXISTS fk_audit_logs_estate_id_estates"
        )

    if _has_column(bind, "audit_logs", "estate_id"):
        op.drop_index("ix_audit_logs_estate_id", table_name="audit_logs")
        op.drop_column("audit_logs", "estate_id")
