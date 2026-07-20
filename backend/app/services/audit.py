"""Audit logging service."""

from datetime import datetime
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit import AuditLog
import structlog

logger = structlog.get_logger()


class AuditService:
    """Log sensitive actions for compliance."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def log_action(
        self,
        user_id: UUID,
        action: str,
        resource_type: str,
        resource_id: str,
        details: dict = None,
    ) -> AuditLog:
        """Log an audit event."""
        audit = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            timestamp=datetime.now(),
        )
        self.db.add(audit)
        await self.db.commit()
        
        logger.info(
            "audit_event",
            user_id=str(user_id),
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
        )
        
        return audit