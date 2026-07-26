"""
API Dependencies compatibility layer.
"""

from app.db.session import get_db
from app.core.deps import get_current_user, require_permissions, require_roles

__all__ = ["get_db", "get_current_user", "require_permissions", "require_roles"]
