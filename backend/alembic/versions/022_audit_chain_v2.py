"""Add versioned per-estate and global audit chain metadata.

This migration preserves all legacy audit rows and hashes. Legacy rows remain
unversioned and are explicitly classified as unverifiable by the new verifier.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "022_audit_chain_v2"
down_revision: str | None = "021_role_based_rls"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()

    if bind.dialect.name != "postgresql":
        raise RuntimeError("022_audit_chain_v2 requires PostgreSQL for append-only chain semantics")

    inspector = sa.inspect(bind)
    if "audit_logs" not in inspector.get_table_names():
        raise RuntimeError("022_audit_chain_v2 requires the audit_logs table")

    audit_columns = {column["name"] for column in inspector.get_columns("audit_logs")}
    with op.batch_alter_table("audit_logs") as batch:
        if "hash_version" not in audit_columns:
            batch.add_column(sa.Column("hash_version", sa.Integer(), nullable=True))
        if "chain_scope" not in audit_columns:
            batch.add_column(sa.Column("chain_scope", sa.String(length=64), nullable=True))
        if "chain_scope_id" not in audit_columns:
            batch.add_column(sa.Column("chain_scope_id", sa.String(length=128), nullable=True))

    if "audit_chain_heads" not in inspector.get_table_names():
        op.create_table(
            "audit_chain_heads",
            sa.Column("chain_scope", sa.String(length=64), nullable=False),
            sa.Column("chain_scope_id", sa.String(length=128), nullable=False),
            sa.Column("latest_entry_hash", sa.String(length=64), nullable=False),
            sa.Column("latest_audit_id", sa.BigInteger(), nullable=True),
            sa.Column("hash_version", sa.Integer(), nullable=False, server_default=sa.text("2")),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.PrimaryKeyConstraint("chain_scope", "chain_scope_id", name="pk_audit_chain_heads"),
        )

    inspector = sa.inspect(bind)
    audit_indexes = {index["name"] for index in inspector.get_indexes("audit_logs")}
    if "ix_audit_logs_hash_version" not in audit_indexes:
        op.create_index(
            "ix_audit_logs_hash_version",
            "audit_logs",
            ["hash_version"],
            unique=False,
        )
    if "ix_audit_logs_chain_scope" not in audit_indexes:
        op.create_index(
            "ix_audit_logs_chain_scope",
            "audit_logs",
            ["chain_scope", "chain_scope_id"],
            unique=False,
        )


def downgrade() -> None:
    """Forward-only integrity migration: legacy records and v2 chain data are preserved."""
    raise RuntimeError(
        "022_audit_chain_v2 is forward-only; historical chain data must not be rewritten"
    )
