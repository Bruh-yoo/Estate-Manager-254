"""Add estate branding and tenant settings columns.

Revision ID: 010_estate_branding
Revises: 009_pending_mfa_secret
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "010_estate_branding"
down_revision = "009_pending_mfa_secret"
branch_labels = None
depends_on = None


def _has_column(bind, table: str, column: str) -> bool:
    insp = sa.inspect(bind)
    return any(c.get("name") == column for c in insp.get_columns(table))


def upgrade() -> None:
    bind = op.get_bind()
    if not _has_column(bind, "estates", "logo_url"):
        op.add_column("estates", sa.Column("logo_url", sa.String(500), nullable=True))
    if not _has_column(bind, "estates", "branding"):
        op.add_column("estates", sa.Column("branding", JSONB, nullable=True))
    if not _has_column(bind, "estates", "settings"):
        op.add_column("estates", sa.Column("settings", JSONB, nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    if _has_column(bind, "estates", "settings"):
        op.drop_column("estates", "settings")
    if _has_column(bind, "estates", "branding"):
        op.drop_column("estates", "branding")
    if _has_column(bind, "estates", "logo_url"):
        op.drop_column("estates", "logo_url")
