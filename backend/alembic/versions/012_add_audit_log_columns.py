"""
Add missing columns to audit_logs table.

The 001_initial_schema.py migration created the audit_logs table but
omitted columns that exist on the AuditLog ORM model:
- session_id
- request_id
- correlation_id
- risk_score

These are populated during authentication events; missing columns caused
asyncpg.UndefinedColumnError -> 500 on registration/login.

Revision ID: 012_add_audit_log_columns
Revises: 011_add_backup_data_columns
Create Date: 2026-10-07
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '012_add_audit_log_columns'
down_revision = '011_add_backup_data_columns'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('audit_logs', sa.Column('session_id', sa.String(100), nullable=True))
    op.add_column('audit_logs', sa.Column('request_id', sa.String(100), nullable=True))
    op.add_column('audit_logs', sa.Column('correlation_id', sa.String(100), nullable=True))
    op.add_column('audit_logs', sa.Column('risk_score', sa.Float, server_default=sa.text('0.0'), nullable=True))


def downgrade() -> None:
    op.drop_column('audit_logs', 'risk_score')
    op.drop_column('audit_logs', 'correlation_id')
    op.drop_column('audit_logs', 'request_id')
    op.drop_column('audit_logs', 'session_id')