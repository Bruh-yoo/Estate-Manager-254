"""Zones table and plots.zone_id for Excel estate layout.

Revision ID: 012_zones_and_plot_zone
Revises: 011_user_mfa_json_columns
"""

import sqlalchemy as sa

from alembic import op

revision = "012_zones_and_plot_zone"
down_revision = "011_user_mfa_json_columns"
branch_labels = None
depends_on = None


def _has_table(bind, name: str) -> bool:
    return name in sa.inspect(bind).get_table_names()


def _has_column(bind, table: str, column: str) -> bool:
    return any(c.get("name") == column for c in sa.inspect(bind).get_columns(table))


def upgrade() -> None:
    bind = op.get_bind()
    if not _has_table(bind, "zones"):
        op.create_table(
            "zones",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(100), nullable=False),
            sa.Column("code", sa.String(20), nullable=False, unique=True),
            sa.Column("description", sa.String(500), nullable=True),
            sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
            ),
        )
    if not _has_column(bind, "plots", "zone_id"):
        op.add_column(
            "plots",
            sa.Column("zone_id", sa.Integer(), sa.ForeignKey("zones.id", ondelete="SET NULL"), nullable=True),
        )
        op.create_index("idx_plots_zone_id", "plots", ["zone_id"])


def downgrade() -> None:
    bind = op.get_bind()
    if _has_column(bind, "plots", "zone_id"):
        op.drop_index("idx_plots_zone_id", table_name="plots")
        op.drop_column("plots", "zone_id")
    if _has_table(bind, "zones"):
        op.drop_table("zones")
