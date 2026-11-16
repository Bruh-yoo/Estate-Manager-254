"""Add must_change_password tracking for default seed/Excel passwords.

Revision ID: 014_must_change_password
Revises: 013_rbac_role_permissions
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "014_must_change_password"
down_revision: Union[str, None] = "013_rbac_role_permissions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(bind, table: str, column: str) -> bool:
    insp = sa.inspect(bind)
    return any(c.get("name") == column for c in insp.get_columns(table))


def upgrade() -> None:
    bind = op.get_bind()
    if not _has_column(bind, "users", "must_change_password"):
        op.add_column(
            "users",
            sa.Column(
                "must_change_password",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("false"),
            ),
        )
    if not _has_column(bind, "users", "default_password_prompts"):
        op.add_column(
            "users",
            sa.Column(
                "default_password_prompts",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("0"),
            ),
        )


def downgrade() -> None:
    bind = op.get_bind()
    if _has_column(bind, "users", "default_password_prompts"):
        op.drop_column("users", "default_password_prompts")
    if _has_column(bind, "users", "must_change_password"):
        op.drop_column("users", "must_change_password")
