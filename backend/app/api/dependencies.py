"""
API Dependencies compatibility layer.
"""

from app.core.deps import get_current_user, require_permissions, require_roles
from app.db.session import get_db

__all__ = ["get_current_user", "get_db", "require_permissions", "require_roles"]
