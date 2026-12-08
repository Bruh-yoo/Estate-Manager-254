"""
Combined service for Maintenance, Visitor, Communications, Gate Control.
Implements all core CRUD and business logic operations.
"""

from datetime import datetime
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import apply_optional_estate_scope
from app.models.maintenance import (
    MaintenanceRequest,
)
from app.models.user import User
from app.models.visitor import VisitorRegistration, VisitorLog
from app.models.communications import (
    CommunicationsMessage,
    CommunicationsTemplate,
)
from app.models.gate import GateAccess, GateAccessLog


class DomainServicesHub:
    """Combined service hub for all 4 modules."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== MAINTENANCE ====================

    async def create_maintenance_request(
        self,
        issue_type: str,
        description: str,
        priority: str,
        location: str,
        user_id: UUID,
    ) -> MaintenanceRequest:
        """Create maintenance request."""
        request = MaintenanceRequest(
            issue_type=issue_type,
            description=description,
            priority=priority,
            location=location,
            requested_by=user_id,
            requested_at=datetime.utcnow(),
        )
        self.db.add(request)
        await self.db.flush()
        await self.db.refresh(request)
        return request

    async def list_maintenance_requests(
        self,
        priority: Optional[str] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[MaintenanceRequest], int]:
        """List maintenance requests."""
        query = select(MaintenanceRequest)

        if priority:
            query = query.where(MaintenanceRequest.priority == priority)
        if status:
            query = query.where(MaintenanceRequest.status == status)

        count_stmt = select(func.count(MaintenanceRequest.id))
        count_result = await self.db.execute(count_stmt)
        total = int(count_result.scalar() or 0)

        query = query.order_by(desc(MaintenanceRequest.requested_at)).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    # ==================== VISITOR ====================

    async def register_visitor(
        self,
        visitor_name: str,
        purpose: str,
        host_member_id: UUID,
        expected_check_in: datetime,
        expected_check_out: Optional[datetime],
        user_id: UUID,
        visitor_phone: Optional[str] = None,
    ) -> VisitorRegistration:
        """Register visitor."""
        registration = VisitorRegistration(
            visitor_name=visitor_name,
            visitor_phone=visitor_phone,
            purpose=purpose,
            host_member_id=host_member_id,
            expected_check_in=expected_check_in,
            expected_check_out=expected_check_out,
            registered_by=user_id,
            registered_at=datetime.utcnow(),
        )
        self.db.add(registration)
        await self.db.flush()
        await self.db.refresh(registration)
        return registration

    async def check_in_visitor(
        self, registration_id: int, user_id: UUID
    ) -> VisitorLog:
        """Check in visitor."""
        log = VisitorLog(
            registration_id=registration_id,
            check_in_at=datetime.utcnow(),
            checked_in_by=user_id,
        )
        self.db.add(log)

        # Update registration status
        registration = await self.db.get(VisitorRegistration, registration_id)
        if registration:
            registration.status = "checked_in"

        await self.db.flush()
        await self.db.refresh(log)
        return log

    async def check_out_visitor(
        self, registration_id: int, user_id: UUID
    ) -> VisitorLog:
        """Check out visitor."""
        # Get most recent log
        stmt = (
            select(VisitorLog)
            .where(VisitorLog.registration_id == registration_id)
            .order_by(desc(VisitorLog.created_at))
            .limit(1)
        )
        result = await self.db.execute(stmt)
        log = result.scalar_one_or_none()

        if log:
            log.check_out_at = datetime.utcnow()
            log.checked_out_by = user_id
        else:
            log = VisitorLog(
                registration_id=registration_id,
                check_out_at=datetime.utcnow(),
                checked_out_by=user_id,
            )
            self.db.add(log)

        # Update registration status
        registration = await self.db.get(VisitorRegistration, registration_id)
        if registration:
            registration.status = "checked_out"

        await self.db.flush()
        await self.db.refresh(log)
        return log

    # ==================== COMMUNICATIONS ====================

    async def send_message(
        self,
        recipient_id: UUID,
        sender_id: UUID,
        message_type: str,
        channel: str,
        content: str,
        subject: Optional[str] = None,
        estate_id: Optional[int] = None,
    ) -> CommunicationsMessage:
        """Send message."""
        message = CommunicationsMessage(
            recipient_id=recipient_id,
            sender_id=sender_id,
            message_type=message_type,
            channel=channel,
            subject=subject,
            content=content,
            status="queued",
            estate_id=estate_id,
        )
        self.db.add(message)
        await self.db.flush()
        await self.db.refresh(message)
        return message

    async def list_messages(
        self,
        recipient_id: Optional[UUID] = None,
        status: Optional[str] = None,
        channel: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
        estate_id: Optional[int] = None,
        current_user: Optional[User] = None,
    ) -> Tuple[List[CommunicationsMessage], int]:
        """List messages."""
        query = select(CommunicationsMessage)
        count_stmt = select(func.count(CommunicationsMessage.id))

        if current_user is not None:
            query = apply_optional_estate_scope(query, CommunicationsMessage, current_user)
            count_stmt = apply_optional_estate_scope(
                count_stmt, CommunicationsMessage, current_user
            )
        elif estate_id is not None:
            query = query.where(CommunicationsMessage.estate_id == estate_id)
            count_stmt = count_stmt.where(CommunicationsMessage.estate_id == estate_id)
        if recipient_id:
            query = query.where(CommunicationsMessage.recipient_id == recipient_id)
            count_stmt = count_stmt.where(CommunicationsMessage.recipient_id == recipient_id)
        if status:
            query = query.where(CommunicationsMessage.status == status)
            count_stmt = count_stmt.where(CommunicationsMessage.status == status)
        if channel:
            query = query.where(CommunicationsMessage.channel == channel)
            count_stmt = count_stmt.where(CommunicationsMessage.channel == channel)

        count_result = await self.db.execute(count_stmt)
        total = int(count_result.scalar() or 0)

        query = query.order_by(desc(CommunicationsMessage.created_at)).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def create_template(
        self,
        name: str,
        template_type: str,
        channel: str,
        content: str,
        user_id: UUID,
        subject: Optional[str] = None,
        estate_id: Optional[int] = None,
    ) -> CommunicationsTemplate:
        """Create message template."""
        template = CommunicationsTemplate(
            name=name,
            template_type=template_type,
            channel=channel,
            subject=subject,
            content=content,
            created_by=user_id,
            estate_id=estate_id,
        )
        self.db.add(template)
        await self.db.flush()
        await self.db.refresh(template)
        return template

    # ==================== GATE CONTROL ====================

    async def grant_access(
        self,
        access_type: str,
        access_level: str,
        user_id: UUID,
        member_id: Optional[UUID] = None,
        visitor_id: Optional[int] = None,
        vehicle_plate: Optional[str] = None,
        expires_at: Optional[datetime] = None,
        reason: Optional[str] = None,
    ) -> GateAccess:
        """Grant gate access."""
        access = GateAccess(
            access_type=access_type,
            member_id=member_id,
            visitor_id=visitor_id,
            vehicle_plate=vehicle_plate,
            access_level=access_level,
            granted_by=user_id,
            granted_at=datetime.utcnow(),
            expires_at=expires_at,
            reason=reason,
            is_active=True,
        )
        self.db.add(access)
        await self.db.flush()
        await self.db.refresh(access)
        return access

    async def log_access_attempt(
        self,
        access_id: int,
        access_granted: bool,
        reason_denied: Optional[str] = None,
    ) -> GateAccessLog:
        """Log access attempt."""
        log = GateAccessLog(
            access_id=access_id,
            access_granted=access_granted,
            reason_denied=reason_denied,
            accessed_at=datetime.utcnow(),
        )
        self.db.add(log)
        await self.db.flush()
        await self.db.refresh(log)
        return log

    async def validate_access(self, access_id: int) -> Tuple[bool, Optional[str]]:
        """Validate gate access."""
        access = await self.db.get(GateAccess, access_id)

        if not access:
            return False, "Access record not found"

        if not access.is_active:
            return False, "Access is inactive"

        if access.expires_at and access.expires_at < datetime.utcnow():
            return False, "Access has expired"

        return True, None

    async def revoke_access(self, access_id: int) -> Optional[GateAccess]:
        """Revoke gate access."""
        access = await self.db.get(GateAccess, access_id)
        if access:
            access.is_active = False
            await self.db.flush()
            await self.db.refresh(access)
        return access

    async def list_access_logs(
        self,
        access_id: Optional[int] = None,
        granted_only: bool = False,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[GateAccessLog], int]:
        """List access logs."""
        query = select(GateAccessLog)

        if access_id:
            query = query.where(GateAccessLog.access_id == access_id)
        if granted_only:
            query = query.where(GateAccessLog.access_granted)

        count_stmt = select(func.count(GateAccessLog.id))
        count_result = await self.db.execute(count_stmt)
        total = int(count_result.scalar() or 0)

        query = query.order_by(desc(GateAccessLog.accessed_at)).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total
