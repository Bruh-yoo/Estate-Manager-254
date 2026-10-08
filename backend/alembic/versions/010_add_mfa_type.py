"""
Add missing mfa_type column to the users table (required by the User model).

Revision ID: 010_add_mfa_type
Revises: 009_pending_mfa_secret
Create Date: 2026-10-07
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '010_add_mfa_type'
down_revision = '009_pending_mfa_secret'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add the missing mfa_type column (totp / webauthn) to the users table
    op.add_column('users', sa.Column('mfa_type', sa.String(20), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'mfa_type')