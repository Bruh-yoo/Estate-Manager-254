"""
Add estate tenant scoping + account lockout columns.

Revision ID: 008_estate_tenant_lockout
Revises: 007_mpesa_idempotency_unique
Created: 2026-09-11
Description: Creates estates table and adds nullable estate_id FK columns to
    users, members, contributions, payments and maintenance_requests, plus
    failed_login_attempts/locked_until on users for brute-force lockout.
    Uses batch mode + IF NOT EXISTS style guards so it runs on both
    PostgreSQL and SQLite (test) backends.
"""

# revision identifiers, used by Alembic.
revision = "008_estate_tenant_lockout"
down_revision = "007_mpesa_idempotency_unique"
branch_labels = None
depends_on = None

import sqlalchemy as sa

from alembic import op


def _has_column(bind, table: str, column: str) -> bool:
    try:
        insp = sa.inspect(bind)
        return any(c.get("name") == column for c in insp.get_columns(table))
    except Exception:
        return False


def _has_table(bind, table: str) -> bool:
    try:
        return table in sa.inspect(bind).get_table_names()
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    if not _has_table(bind, "estates"):
        op.create_table(
            "estates",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("code", sa.String(50), nullable=False),
            sa.Column("description", sa.String(500), nullable=True),
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.UniqueConstraint("code", name="uq_estates_code"),
        )
        op.create_index("ix_estates_code", "estates", ["code"], unique=True)
        op.create_index("ix_estates_id", "estates", ["id"], unique=False)

    targets = [
        ("users", "estate_id"),
        ("members", "estate_id"),
        ("contributions", "estate_id"),
        ("payments", "estate_id"),
        ("maintenance_requests", "estate_id"),
    ]
    for table, column in targets:
        if _has_table(bind, table) and not _has_column(bind, table, column):
            with op.batch_alter_table(table) as batch:
                batch.add_column(sa.Column(column, sa.Integer(), nullable=True))
                batch.create_index(f"ix_{table}_{column}", [column])
                try:
                    batch.create_foreign_key(
                        f"fk_{table}_{column}_estates",
                        "estates",
                        [column],
                        ["id"],
                        ondelete="SET NULL",
                    )
                except Exception:
                    pass  # SQLite batch FK creation may fail; column still added

    if _has_table(bind, "users"):
        if not _has_column(bind, "users", "failed_login_attempts"):
            with op.batch_alter_table("users") as batch:
                batch.add_column(
                    sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0")
                )
        if not _has_column(bind, "users", "locked_until"):
            with op.batch_alter_table("users") as batch:
                batch.add_column(sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    for table, column in [
        ("maintenance_requests", "estate_id"),
        ("payments", "estate_id"),
        ("contributions", "estate_id"),
        ("members", "estate_id"),
        ("users", "estate_id"),
    ]:
        if _has_table(bind, table) and _has_column(bind, table, column):
            with op.batch_alter_table(table) as batch:
                try:
                    batch.drop_constraint(f"fk_{table}_{column}_estates", type_="foreignkey")
                except Exception:
                    pass
                try:
                    batch.drop_index(f"ix_{table}_{column}")
                except Exception:
                    pass
                try:
                    batch.drop_column(column)
                except Exception:
                    pass
    if _has_table(bind, "users"):
        for column in ("locked_until", "failed_login_attempts"):
            if _has_column(bind, "users", column):
                with op.batch_alter_table("users") as batch:
                    try:
                        batch.drop_column(column)
                    except Exception:
                        pass
    if _has_table(bind, "estates"):
        try:
            op.drop_index("ix_estates_id", table_name="estates")
        except Exception:
            pass
        try:
            op.drop_index("ix_estates_code", table_name="estates")
        except Exception:
            pass
        op.drop_table("estates")
