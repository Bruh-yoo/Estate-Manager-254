"""Add pending_mfa_secret column for temporary MFA enrollment storage.

Revision ID: 009_pending_mfa_secret
Revises: 008_estate_tenant_lockout
Created: 2026-09-20
Description: Adds a nullable ``pending_mfa_secret`` column to the users table.
    This column temporarily holds the MFA secret while a user is enrolling in
    TOTP MFA (between /auth/mfa/setup and /auth/mfa/verify).  Once verified
    the secret is promoted to ``mfa_secret`` and this column is cleared.
"""

# revision identifiers, used by Alembic.
revision = "009_pending_mfa_secret"
down_revision = "008_estate_tenant_lockout"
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
    if _has_table(bind, "users") and not _has_column(bind, "users", "pending_mfa_secret"):
        with op.batch_alter_table("users") as batch:
            batch.add_column(
                sa.Column("pending_mfa_secret", sa.String(255), nullable=True)
            )


def downgrade() -> None:
    bind = op.get_bind()
    if _has_table(bind, "users") and _has_column(bind, "users", "pending_mfa_secret"):
        with op.batch_alter_table("users") as batch:
            try:
                batch.drop_column("pending_mfa_secret")
            except Exception:
                pass
