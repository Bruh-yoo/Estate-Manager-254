"""
Security API endpoints - Incident management, alerts, and responses.

Routes:
  POST   /api/v1/security/incidents              Create incident
  GET    /api/v1/security/incidents              List incidents
  GET    /api/v1/security/incidents/{id}         Get incident
  PUT    /api/v1/security/incidents/{id}         Update incident
  
  POST   /api/v1/security/alerts                 Create alert
  GET    /api/v1/security/alerts                 List alerts
  GET    /api/v1/security/alerts/{id}            Get alert
  POST   /api/v1/security/alerts/{id}/acknowledge
  POST   /api/v1/security/alerts/{id}/escalate
  
  POST   /api/v1/security/responses              Create response
  GET    /api/v1/security/responses              List responses
  PUT    /api/v1/security/responses/{id}         Update response
  
  GET    /api/v1/security/summary                Incident summary
  GET    /api/v1/security/dashboard              Dashboard data
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_current_user
from app.core.security import verify_permission
from app.models.user import User
from app.schemas.security import (
    SecurityIncidentCreate,
    SecurityIncidentUpdate,
    SecurityIncidentResponse,
    SecurityAlertCreate,
    SecurityAlertUpdate,
    SecurityAlertResponse,
    SecurityResponseCreate,
    SecurityResponseUpdate,
    SecurityResponseDetail,
    SecurityIncidentSummary,
    SecurityDashboard,
)
from app.services.security import SecurityService

router = APIRouter(prefix="/api/v1/security", tags=["security"])


# ==================== INCIDENTS ====================

@router.post("/incidents", response_model=SecurityIncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_incident(
    data: SecurityIncidentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityIncidentResponse:
    """Create security incident."""
    await verify_permission(current_user, "security:write", db)
    
    service = SecurityService(db)
    incident = await service.create_incident(data, current_user.id)
    await db.commit()
    return incident


@router.get("/incidents", response_model=dict)
async def list_incidents(
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    incident_type: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List incidents."""
    await verify_permission(current_user, "security:read", db)
    
    service = SecurityService(db)
    incidents, total = await service.list_incidents(
        severity=severity,
        status=status,
        incident_type=incident_type,
        skip=skip,
        limit=limit,
    )
    return {
        "items": incidents,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/incidents/{incident_id}", response_model=SecurityIncidentResponse)
async def get_incident(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityIncidentResponse:
    """Get incident details."""
    await verify_permission(current_user, "security:read", db)
    
    service = SecurityService(db)
    incident = await service.get_incident(incident_id)
    
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    return incident


@router.put("/incidents/{incident_id}", response_model=SecurityIncidentResponse)
async def update_incident(
    incident_id: int,
    data: SecurityIncidentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityIncidentResponse:
    """Update incident."""
    await verify_permission(current_user, "security:write", db)
    
    service = SecurityService(db)
    incident = await service.update_incident(incident_id, data, current_user.id)
    
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    await db.commit()
    return incident


# ==================== ALERTS ====================

@router.post("/alerts", response_model=SecurityAlertResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(
    data: SecurityAlertCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityAlertResponse:
    """Create security alert."""
    await verify_permission(current_user, "security:write", db)
    
    service = SecurityService(db)
    alert = await service.create_alert(data, current_user.id)
    await db.commit()
    return alert


@router.get("/alerts", response_model=dict)
async def list_alerts(
    priority: Optional[str] = Query(None),
    is_acknowledged: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List alerts."""
    await verify_permission(current_user, "security:read", db)
    
    service = SecurityService(db)
    alerts, total = await service.list_alerts(
        priority=priority,
        is_acknowledged=is_acknowledged,
        skip=skip,
        limit=limit,
    )
    return {
        "items": alerts,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/alerts/{alert_id}", response_model=SecurityAlertResponse)
async def get_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityAlertResponse:
    """Get alert details."""
    await verify_permission(current_user, "security:read", db)
    
    service = SecurityService(db)
    alert = await service.get_alert(alert_id)
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return alert


@router.post("/alerts/{alert_id}/acknowledge", response_model=SecurityAlertResponse)
async def acknowledge_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityAlertResponse:
    """Acknowledge alert."""
    await verify_permission(current_user, "security:write", db)
    
    service = SecurityService(db)
    alert = await service.acknowledge_alert(alert_id, current_user.id)
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    await db.commit()
    return alert


@router.post("/alerts/{alert_id}/escalate", response_model=SecurityAlertResponse)
async def escalate_alert(
    alert_id: int,
    reason: str = Query(...),
    escalate_to: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityAlertResponse:
    """Escalate alert."""
    await verify_permission(current_user, "security:write", db)
    
    from uuid import UUID
    
    service = SecurityService(db)
    alert = await service.escalate_alert(
        alert_id,
        reason,
        UUID(escalate_to),
        current_user.id,
    )
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    await db.commit()
    return alert


# ==================== RESPONSES ====================

@router.post("/responses", response_model=SecurityResponseDetail, status_code=status.HTTP_201_CREATED)
async def create_response(
    data: SecurityResponseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityResponseDetail:
    """Create security response."""
    await verify_permission(current_user, "security:write", db)
    
    service = SecurityService(db)
    response = await service.create_response(data, current_user.id)
    await db.commit()
    return response


@router.get("/responses", response_model=dict)
async def list_responses(
    incident_id: int = Query(...),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List responses for incident."""
    await verify_permission(current_user, "security:read", db)
    
    service = SecurityService(db)
    responses, total = await service.list_responses(
        incident_id=incident_id,
        skip=skip,
        limit=limit,
    )
    return {
        "items": responses,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.put("/responses/{response_id}", response_model=SecurityResponseDetail)
async def update_response(
    response_id: int,
    data: SecurityResponseUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityResponseDetail:
    """Update response."""
    await verify_permission(current_user, "security:write", db)
    
    service = SecurityService(db)
    response = await service.update_response(response_id, data, current_user.id)
    
    if not response:
        raise HTTPException(status_code=404, detail="Response not found")
    
    await db.commit()
    return response


# ==================== REPORTING ====================

@router.get("/summary", response_model=dict)
async def get_incident_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get incident summary."""
    await verify_permission(current_user, "security:read", db)
    
    service = SecurityService(db)
    summary = await service.get_incident_summary()
    return summary


@router.get("/dashboard", response_model=SecurityDashboard)
async def get_security_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityDashboard:
    """Get security dashboard."""
    await verify_permission(current_user, "security:read", db)
    
    service = SecurityService(db)
    
    # Get data
    summary_dict = await service.get_incident_summary()
    unack_count = await service.get_unacknowledged_alerts()
    
    # Get critical incidents
    critical_incidents, _ = await service.list_incidents(
        severity="critical", limit=5
    )
    
    # Get recent alerts
    recent_alerts, _ = await service.list_alerts(limit=10)
    
    # Build summary
    incident_summary = SecurityIncidentSummary(
        total_incidents=summary_dict["total_incidents"],
        open_count=summary_dict["open_count"],
        investigating_count=0,  # Simplified
        resolved_count=0,
        closed_count=0,
        critical_count=summary_dict["severity_distribution"].get("critical", 0),
        high_count=summary_dict["severity_distribution"].get("high", 0),
        medium_count=summary_dict["severity_distribution"].get("medium", 0),
        low_count=summary_dict["severity_distribution"].get("low", 0),
        trend_last_30_days=summary_dict["last_30_days"],
    )
    
    return SecurityDashboard(
        total_incidents=summary_dict["total_incidents"],
        open_incidents=summary_dict["open_count"],
        unacknowledged_alerts=unack_count,
        pending_responses=0,  # Simplified
        critical_incidents=critical_incidents,
        recent_alerts=recent_alerts,
        incident_summary=incident_summary,
    )
