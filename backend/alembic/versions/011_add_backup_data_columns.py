"""
Add missing JSON columns (backup_codes, webauthn_credentials, trusted_devices)
to the users table (required by the User model).

Revision ID: 011_add_backup_data_columns
Revises: 010_add_mfa_type
Create Date: 2026-10-07
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '011_add_backup_data_columns'
down_revision = '010_add_mfa_type'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('backup_codes', sa.JSON(), nullable=True))
    op.add_column('users', sa.Column('webauthn_credentials', sa.JSON(), nullable=True))
    op.add_column('users', sa.Column('trusted_devices', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'trusted_devices')
    op.drop_column('users', 'webauthn_credentials')
    op.drop_column('users', 'backup_codes')