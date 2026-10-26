"""Tighten RBAC role permission JSON for member + board.

Revision ID: 013
Revises: 012
Create Date: 2026-10-21
"""

from __future__ import annotations

import json
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "013_rbac_role_permissions"
down_revision: Union[str, None] = "012_zones_and_plot_zone"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Member: no estate-wide member roster. Plot list is ownership-filtered in the API.
MEMBER_PERMISSIONS = {
    "profile:view": True,
    "payments:read": True,
    "contributions:read": True,
    "properties:read": True,
}

# Board: roster + governance + read-only finance for portal.
BOARD_PERMISSIONS = {
    "governance:access": True,
    "governance:manage": True,
    "security:view": True,
    "reports:view": True,
    "members:read": True,
    "finance:read": True,
    "profile:view": True,
}

# Admin operational governance writes (meetings/resolutions).
ADMIN_PERMISSIONS = {
    "admin": True,
    "members:read": True,
    "members:manage": True,
    "properties:read": True,
    "properties:manage": True,
    "contributions:read": True,
    "contributions:manage": True,
    "payments:read": True,
    "payments:manage": True,
    "finance:read": True,
    "reports:view": True,
    "settings:edit": True,
    "governance:access": True,
    "governance:manage": True,
    "security:view": True,
    "profile:view": True,
}

MEMBER_PERMISSIONS_DOWN = {
    "profile:view": True,
    "payments:read": True,
    "members:read": True,
    "properties:read": True,
    "contributions:read": True,
}

BOARD_PERMISSIONS_DOWN = {
    "governance:access": True,
    "governance:manage": True,
    "security:view": True,
    "reports:view": True,
    "members:read": True,
    "profile:view": True,
}


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text("UPDATE roles SET permissions = CAST(:perms AS jsonb) WHERE name = 'member'"),
        {"perms": json.dumps(MEMBER_PERMISSIONS)},
    )
    conn.execute(
        sa.text("UPDATE roles SET permissions = CAST(:perms AS jsonb) WHERE name = 'board'"),
        {"perms": json.dumps(BOARD_PERMISSIONS)},
    )
    conn.execute(
        sa.text("UPDATE roles SET permissions = CAST(:perms AS jsonb) WHERE name = 'admin'"),
        {"perms": json.dumps(ADMIN_PERMISSIONS)},
    )


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text("UPDATE roles SET permissions = CAST(:perms AS jsonb) WHERE name = 'member'"),
        {"perms": json.dumps(MEMBER_PERMISSIONS_DOWN)},
    )
    conn.execute(
        sa.text("UPDATE roles SET permissions = CAST(:perms AS jsonb) WHERE name = 'board'"),
        {"perms": json.dumps(BOARD_PERMISSIONS_DOWN)},
    )
