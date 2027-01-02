"""Merge the two existing 019 migration heads.

This revision is history-only. It intentionally contains no DDL.
"""

revision = "020_merge_019_security_heads"
down_revision = (
    "019_audit_log_missing_columns",
    "019_supabase_lockdown",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Reconcile migration history without changing the database schema."""


def downgrade() -> None:
    """Leave the schema unchanged; only Alembic's revision graph moves."""
