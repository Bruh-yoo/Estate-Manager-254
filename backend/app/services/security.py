"""
Security service - Incident management, alerts, and response tracking.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.security import (
    SecurityIncident,
    SecurityAlert,
    SecurityResponse,
    SecurityLog,
)
from app.schemas.security import (
    SecurityIncidentCreate,
    SecurityIncidentUpdate,
    SecurityAlertCreate,
    SecurityAlertUpdate,
    SecurityResponseCreate,
    SecurityResponseUpdate,
)


class SecurityService:
    """Service for security management."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== INCIDENTS ====================

    async def create_incident(
        self, data: SecurityIncidentCreate, user_id: UUID
    ) -> SecurityIncident:
        """Create security incident."""
        incident = SecurityIncident(
            incident_type=data.incident_type,
            severity=data.severity,
            location=data.location,
            description=data.description,
            occurred_at=data.occurred_at,
            reported_by=user_id,
            reported_at=datetime.utcnow(),
            witness_count=data.witness_count,
            evidence_count=data.evidence_count,
        )
        self.db.add(incident)
        await self.db.flush()
        await self.db.refresh(incident)
        
        # Log incident creation
        await self._log_event(
            "incident_created",
            "SecurityIncident",
            incident.id,
            user_id,
            f"Created incident: {data.incident_type}",
        )
        
        return incident

    async def get_incident(self, incident_id: int) -> Optional[SecurityIncident]:
        """Get incident by ID."""
        stmt = (
            select(SecurityIncident)
            .where(SecurityIncident.id == incident_id)
            .options(
                selectinload(SecurityIncident.alerts),
                selectinload(SecurityIncident.responses),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_incidents(
        self,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        incident_type: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[SecurityIncident], int]:
        """List incidents with filtering."""
        query = select(SecurityIncident)
        
        if severity:
            query = query.where(SecurityIncident.severity == severity)
        if status:
            query = query.where(SecurityIncident.status == status)
        if incident_type:
            query = query.where(SecurityIncident.incident_type == incident_type)

        # Count
        count_stmt = select(func.count(SecurityIncident.id))
        if severity:
            count_stmt = count_stmt.where(SecurityIncident.severity == severity)
        if status:
            count_stmt = count_stmt.where(SecurityIncident.status == status)
        if incident_type:
            count_stmt = count_stmt.where(SecurityIncident.incident_type == incident_type)
        
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        query = (
            query.order_by(desc(SecurityIncident.reported_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        incidents = result.scalars().all()
        return incidents, total

    async def update_incident(
        self, incident_id: int, data: SecurityIncidentUpdate, user_id: UUID
    ) -> Optional[SecurityIncident]:
        """Update incident."""
        incident = await self.get_incident(incident_id)
        if not incident:
            return None

        if data.status:
            incident.status = data.status
        if data.severity:
            incident.severity = data.severity
        if data.assigned_to:
            incident.assigned_to = UUID(data.assigned_to)
        if data.resolution_notes:
            incident.resolution_notes = data.resolution_notes
            if data.status == "resolved":
                incident.resolved_at = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(incident)
        
        # Log update
        await self._log_event(
            "incident_updated",
            "SecurityIncident",
            incident.id,
            user_id,
            f"Updated incident status to {incident.status}",
        )
        
        return incident

    # ==================== ALERTS ====================

    async def create_alert(
        self, data: SecurityAlertCreate, user_id: UUID
    ) -> SecurityAlert:
        """Create security alert."""
        alert = SecurityAlert(
            incident_id=data.incident_id,
            alert_type=data.alert_type,
            priority=data.priority,
            title=data.title,
            description=data.description,
            triggered_by=data.triggered_by,
        )
        self.db.add(alert)
        await self.db.flush()
        await self.db.refresh(alert)
        
        await self._log_event(
            "alert_generated",
            "SecurityAlert",
            alert.id,
            user_id,
            f"Generated alert: {data.alert_type}",
        )
        
        return alert

    async def get_alert(self, alert_id: int) -> Optional[SecurityAlert]:
        """Get alert by ID."""
        stmt = select(SecurityAlert).where(SecurityAlert.id == alert_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_alerts(
        self,
        priority: Optional[str] = None,
        is_acknowledged: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[SecurityAlert], int]:
        """List alerts with filtering."""
        query = select(SecurityAlert)
        
        if priority:
            query = query.where(SecurityAlert.priority == priority)
        if is_acknowledged is not None:
            query = query.where(SecurityAlert.is_acknowledged == is_acknowledged)

        count_stmt = select(func.count(SecurityAlert.id))
        if priority:
            count_stmt = count_stmt.where(SecurityAlert.priority == priority)
        if is_acknowledged is not None:
            count_stmt = count_stmt.where(SecurityAlert.is_acknowledged == is_acknowledged)
        
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        query = (
            query.order_by(desc(SecurityAlert.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        alerts = result.scalars().all()
        return alerts, total

    async def acknowledge_alert(self, alert_id: int, user_id: UUID) -> Optional[SecurityAlert]:
        """Acknowledge alert."""
        alert = await self.get_alert(alert_id)
        if not alert:
            return None

        alert.is_acknowledged = True
        alert.acknowledged_by = user_id
        alert.acknowledged_at = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(alert)
        
        await self._log_event(
            "alert_acknowledged",
            "SecurityAlert",
            alert.id,
            user_id,
            f"Acknowledged alert",
        )
        
        return alert

    async def escalate_alert(
        self, alert_id: int, reason: str, escalate_to: UUID, user_id: UUID
    ) -> Optional[SecurityAlert]:
        """Escalate alert."""
        alert = await self.get_alert(alert_id)
        if not alert:
            return None

        alert.is_escalated = True
        alert.escalated_to = escalate_to
        alert.escalation_reason = reason

        await self.db.flush()
        await self.db.refresh(alert)
        
        await self._log_event(
            "alert_escalated",
            "SecurityAlert",
            alert.id,
            user_id,
            f"Escalated alert: {reason}",
        )
        
        return alert

    # ==================== RESPONSES ====================

    async def create_response(
        self, data: SecurityResponseCreate, user_id: UUID
    ) -> SecurityResponse:
        """Create security response."""
        response = SecurityResponse(
            incident_id=data.incident_id,
            response_type=data.response_type,
            action_taken=data.action_taken,
            taken_by=user_id,
        )
        self.db.add(response)
        await self.db.flush()
        await self.db.refresh(response)
        
        await self._log_event(
            "response_taken",
            "SecurityResponse",
            response.id,
            user_id,
            f"Response action: {data.response_type}",
        )
        
        return response

    async def get_response(self, response_id: int) -> Optional[SecurityResponse]:
        """Get response by ID."""
        stmt = select(SecurityResponse).where(SecurityResponse.id == response_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_responses(
        self, incident_id: int, skip: int = 0, limit: int = 100
    ) -> Tuple[List[SecurityResponse], int]:
        """List responses for incident."""
        query = select(SecurityResponse).where(SecurityResponse.incident_id == incident_id)

        count_stmt = select(func.count(SecurityResponse.id)).where(
            SecurityResponse.incident_id == incident_id
        )
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        responses = result.scalars().all()
        return responses, total

    async def update_response(
        self, response_id: int, data: SecurityResponseUpdate, user_id: UUID
    ) -> Optional[SecurityResponse]:
        """Update response."""
        response = await self.get_response(response_id)
        if not response:
            return None

        if data.is_effective is not None:
            response.is_effective = data.is_effective
        if data.effectiveness_notes:
            response.effectiveness_notes = data.effectiveness_notes

        await self.db.flush()
        await self.db.refresh(response)
        
        await self._log_event(
            "response_updated",
            "SecurityResponse",
            response.id,
            user_id,
            f"Updated response effectiveness",
        )
        
        return response

    # ==================== REPORTING ====================

    async def get_incident_summary(self) -> dict:
        """Get incident summary statistics."""
        total = await self.db.execute(select(func.count(SecurityIncident.id)))
        total_count = total.scalar() or 0

        open_stmt = select(func.count(SecurityIncident.id)).where(
            SecurityIncident.status == "open"
        )
        open_result = await self.db.execute(open_stmt)
        open_count = open_result.scalar() or 0

        # By severity
        severity_stats = {}
        for severity in ["critical", "high", "medium", "low"]:
            stmt = select(func.count(SecurityIncident.id)).where(
                SecurityIncident.severity == severity
            )
            result = await self.db.execute(stmt)
            severity_stats[severity] = result.scalar() or 0

        # Last 30 days
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_stmt = select(func.count(SecurityIncident.id)).where(
            SecurityIncident.reported_at >= thirty_days_ago
        )
        recent_result = await self.db.execute(recent_stmt)
        recent_count = recent_result.scalar() or 0

        return {
            "total_incidents": total_count,
            "open_count": open_count,
            "severity_distribution": severity_stats,
            "last_30_days": recent_count,
        }

    async def get_unacknowledged_alerts(self) -> int:
        """Get count of unacknowledged alerts."""
        stmt = select(func.count(SecurityAlert.id)).where(
            SecurityAlert.is_acknowledged == False
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    # ==================== PRIVATE METHODS ====================

    async def _log_event(
        self,
        event_type: str,
        entity_type: str,
        entity_id: int,
        actor_id: Optional[UUID],
        details: Optional[str] = None,
    ) -> None:
        """Log security event."""
        log = SecurityLog(
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            actor_id=actor_id,
            details=details,
        )
        self.db.add(log)
        await self.db.flush()
