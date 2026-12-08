"""Expand estate tenant isolation columns and hash-chained audit logs.

Revision ID: 015_tenant_isolation_and_audit_chain
Revises: 014_must_change_password
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "015_tenant_isolation_and_audit_chain"
down_revision: Union[str, None] = "014_must_change_password"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TENANT_TABLES = (
    "plots",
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

    for table in _TENANT_TABLES:
        if _has_table(bind, table) and not _has_column(bind, table, "estate_id"):
            with op.batch_alter_table(table) as batch:
                batch.add_column(sa.Column("estate_id", sa.Integer(), nullable=True))
                batch.create_index(f"ix_{table}_estate_id", ["estate_id"])
                try:
                    batch.create_foreign_key(
                        f"fk_{table}_estate_id_estates",
                        "estates",
                        ["estate_id"],
                        ["id"],
                        ondelete="SET NULL",
                    )
                except Exception:
                    pass

    if _has_table(bind, "audit_logs"):
        if not _has_column(bind, "audit_logs", "previous_hash"):
            with op.batch_alter_table("audit_logs") as batch:
                batch.add_column(sa.Column("previous_hash", sa.String(64), nullable=True))
        if not _has_column(bind, "audit_logs", "entry_hash"):
            with op.batch_alter_table("audit_logs") as batch:
                batch.add_column(sa.Column("entry_hash", sa.String(64), nullable=True))
                batch.create_index("ix_audit_logs_entry_hash", ["entry_hash"])

        if bind.dialect.name == "postgresql":
            op.execute(
                """
                CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
                RETURNS trigger AS $$
                BEGIN
                    RAISE EXCEPTION 'audit_logs is append-only';
                END;
                $$ LANGUAGE plpgsql;
                """
            )
            op.execute(
                """
                DROP TRIGGER IF EXISTS trg_audit_logs_immutable ON audit_logs;
                CREATE TRIGGER trg_audit_logs_immutable
                BEFORE UPDATE OR DELETE ON audit_logs
                FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_mutation();
                """
            )


def downgrade() -> None:
    bind = op.get_bind()
    if _has_table(bind, "audit_logs"):
        if bind.dialect.name == "postgresql":
            op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_immutable ON audit_logs;")
            op.execute("DROP FUNCTION IF EXISTS prevent_audit_log_mutation();")
        if _has_column(bind, "audit_logs", "entry_hash"):
            with op.batch_alter_table("audit_logs") as batch:
                batch.drop_index("ix_audit_logs_entry_hash")
                batch.drop_column("entry_hash")
        if _has_column(bind, "audit_logs", "previous_hash"):
            with op.batch_alter_table("audit_logs") as batch:
                batch.drop_column("previous_hash")

    for table in reversed(_TENANT_TABLES):
        if _has_table(bind, table) and _has_column(bind, table, "estate_id"):
            with op.batch_alter_table(table) as batch:
                try:
                    batch.drop_index(f"ix_{table}_estate_id")
                except Exception:
                    pass
                batch.drop_column("estate_id")
