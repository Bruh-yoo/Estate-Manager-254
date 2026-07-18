"""${message}

Revision ID: ${revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel
import app.models


# revision identifiers, used by Alembic.
revision = "${revision}"
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade():
    ${upgrades_undecorated | indent(4)}


def downgrade():
    ${downgrades_undecorated | indent(4)}