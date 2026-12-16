"""Add MFA type and JSON credential columns on users.

Revision ID: 011_user_mfa_json_columns
Revises: 010_estate_branding
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "011_user_mfa_json_columns"
down_revision = "010_estate_branding"
branch_labels = None
depends_on = None


def _has_column(bind, table: str, column: str) -> bool:
    insp = sa.inspect(bind)
    return any(c.get("name") == column for c in insp.get_columns(table))


def upgrade() -> None:
    bind = op.get_bind()
    if not _has_column(bind, "users", "mfa_type"):
        op.add_column("users", sa.Column("mfa_type", sa.String(20), nullable=True))
    if not _has_column(bind, "users", "backup_codes"):
        op.add_column(
            "users",
            sa.Column("backup_codes", JSONB, nullable=True, server_default=sa.text("'{}'::jsonb")),
        )
    if not _has_column(bind, "users", "webauthn_credentials"):
        op.add_column(
            "users",
            sa.Column(
                "webauthn_credentials",
                JSONB,
                nullable=True,
                server_default=sa.text("'[]'::jsonb"),
            ),
        )
    if not _has_column(bind, "users", "trusted_devices"):
        op.add_column(
            "users",
            sa.Column(
                "trusted_devices",
                JSONB,
                nullable=True,
                server_default=sa.text("'[]'::jsonb"),
            ),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for col in ("trusted_devices", "webauthn_credentials", "backup_codes", "mfa_type"):
        if _has_column(bind, "users", col):
            op.drop_column("users", col)
