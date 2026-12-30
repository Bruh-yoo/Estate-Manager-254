"""Add audit_logs columns missing from earlier migrations."""

from alembic import op

revision = "019_audit_log_missing_columns"
down_revision = "018_harden_rls_fail_closed"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for column in (
        "session_id VARCHAR(100)",
        "request_id VARCHAR(100)",
        "correlation_id VARCHAR(100)",
        "risk_score DOUBLE PRECISION NOT NULL DEFAULT 0",
        "previous_hash VARCHAR(64)",
        "entry_hash VARCHAR(64)",
    ):
        op.execute(f"ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS {column}")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_audit_logs_entry_hash "
        "ON audit_logs (entry_hash)"
    )


def downgrade() -> None:
    # No-op: some columns may predate this revision, and audit data must be kept.
    pass
