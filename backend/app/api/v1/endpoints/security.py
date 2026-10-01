"""
Security endpoints.

This module provides the security API endpoints:
- CCTV camera management
- Security incident reporting and tracking
- Gate entry/exit management
- Security patrol logging
"""

from datetime import datetime, timezone
from typing import Any, List

from fastapi import Query, APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.security import Camera, GateEntry, PatrolLog, SecurityIncident
from app.models.user import User
from app.schemas.security import (
    CameraCreate,
    CameraResponse,
    CameraUpdate,
    GateCheckout,
    GateEntryCreate,
    GateEntryResponse,
    PatrolLogCreate,
    PatrolLogResponse,
    PatrolLogUpdate,
    SecurityIncidentCreate,
    SecurityIncidentResponse,
    SecurityIncidentUpdate,
)

router = APIRouter()


# ============================================================================
# Camera Endpoints
# ============================================================================


@router.get("/cameras", response_model=List[CameraResponse])
async def list_cameras(
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """
    List all CCTV cameras.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List of CameraResponse objects
    """
    result = await db.execute(select(Camera).offset(skip).limit(limit).order_by(Camera.name))
    cameras = result.scalars().all()
    return cameras


@router.post("/cameras", response_model=CameraResponse)
async def create_camera(
    camera_data: CameraCreate,
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """
    Create a new CCTV camera.

    Args:
        camera_data: Camera creation data
        db: Database session

    Returns:
        Created CameraResponse
    """
    camera = Camera(**camera_data.model_dump())
    db.add(camera)
    await db.commit()
    await db.refresh(camera)
    return camera


@router.get("/cameras/{camera_id}", response_model=CameraResponse)
async def get_camera(
    camera_id: int,
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """
    Get a specific camera by ID.

    Args:
        camera_id: Camera ID
        db: Database session

    Returns:
        CameraResponse
    """
    result = await db.execute(select(Camera).where(Camera.id == camera_id))
    camera = result.scalar_one_or_none()

    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )

    return camera


@router.put("/cameras/{camera_id}", response_model=CameraResponse)
async def update_camera(
    camera_id: int,
    camera_data: CameraUpdate,
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """
    Update a CCTV camera.

    Args:
        camera_id: Camera ID
        camera_data: Update data
        db: Database session

    Returns:
        Updated CameraResponse
    """
    result = await db.execute(select(Camera).where(Camera.id == camera_id))
    camera = result.scalar_one_or_none()

    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )

    for field, value in camera_data.model_dump(exclude_unset=True).items():
        setattr(camera, field, value)

    await db.commit()
    await db.refresh(camera)
    return camera


# ============================================================================
# Security Incident Endpoints
# ============================================================================

from typing import Optional


@router.get("/incidents", response_model=List[SecurityIncidentResponse])
async def list_incidents(
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = None,
    severity: Optional[str] = None,
) -> Any:
    """
    List security incidents with optional filtering.

    Args:
        db: Database session
        status: Filter by status
        severity: Filter by severity

    Returns:
        List of SecurityIncidentResponse objects
    """
    query = select(SecurityIncident)

    if status:
        query = query.where(SecurityIncident.status == status)
    if severity:
        query = query.where(SecurityIncident.severity == severity)

    query = query.order_by(SecurityIncident.occurred_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    incidents = result.scalars().all()
    return incidents


@router.post("/incidents", response_model=SecurityIncidentResponse)
async def create_incident(
    incident_data: SecurityIncidentCreate,
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """
    Report a new security incident.

    Args:
        incident_data: Incident creation data
        db: Database session

    Returns:
        Created SecurityIncidentResponse
    """
    incident = SecurityIncident(
        **incident_data.model_dump(),
        reported_at=datetime.now(timezone.utc),
    )
    db.add(incident)
    await db.commit()
    await db.refresh(incident)
    return incident


@router.get("/incidents/{incident_id}", response_model=SecurityIncidentResponse)
async def get_incident(
    incident_id: int,
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """
    Get a specific security incident.

    Args:
        incident_id: Incident ID
        db: Database session

    Returns:
        SecurityIncidentResponse
    """
    result = await db.execute(select(SecurityIncident).where(SecurityIncident.id == incident_id))
    incident = result.scalar_one_or_none()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return incident


@router.put("/incidents/{incident_id}", response_model=SecurityIncidentResponse)
async def update_incident(
    incident_id: int,
    incident_data: SecurityIncidentUpdate,
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """
    Update a security incident.

    Args:
        incident_id: Incident ID
        incident_data: Update data
        db: Database session

    Returns:
        Updated SecurityIncidentResponse
    """
    result = await db.execute(select(SecurityIncident).where(SecurityIncident.id == incident_id))
    incident = result.scalar_one_or_none()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    for field, value in incident_data.model_dump(exclude_unset=True).items():
        setattr(incident, field, value)

    await db.commit()
    await db.refresh(incident)
    return incident


# ============================================================================
# Gate Entry Endpoints
# ============================================================================


@router.post("/gate/entry", response_model=GateEntryResponse)
async def gate_entry(
    entry_data: GateEntryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Record a gate entry.

    Requires security, admin, or superadmin role. On-site security staff
    log in and record entries via this endpoint. Gate hardware integrations
    must authenticate as a service account with the security role.
    """
    payload = entry_data.model_dump(exclude_unset=True)
    if not payload.get("entry_time"):
        payload["entry_time"] = datetime.now(timezone.utc)
    entry = GateEntry(**payload, is_inbound=True)
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return entry


@router.post("/gate/checkout/{entry_id}", response_model=GateEntryResponse)
async def gate_checkout(
    entry_id: int,
    checkout_data: GateCheckout,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Record a gate checkout (exit).

    Requires security, admin, or superadmin role. Any authenticated user being
    able to close out arbitrary entry records is a privilege escalation vector.
    """
    result = await db.execute(select(GateEntry).where(GateEntry.id == entry_id))
    entry = result.scalar_one_or_none()

    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entry not found",
        )

    entry.exit_time = checkout_data.exit_time
    await db.commit()
    await db.refresh(entry)
    return entry


@router.get("/gate/entries", response_model=List[GateEntryResponse])
async def list_gate_entries(
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """
    List gate entries.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List of GateEntryResponse objects
    """
    result = await db.execute(
        select(GateEntry).order_by(GateEntry.entry_time.desc()).offset(skip).limit(limit)
    )
    entries = result.scalars().all()
    return entries


# ============================================================================
# Patrol Log Endpoints
# ============================================================================


@router.post("/patrol", response_model=PatrolLogResponse)
async def create_patrol(
    patrol_data: PatrolLogCreate,
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """
    Create a new patrol log entry.

    Args:
        patrol_data: Patrol data
        db: Database session

    Returns:
        Created PatrolLogResponse
    """
    patrol = PatrolLog(**patrol_data.model_dump())
    db.add(patrol)
    await db.commit()
    await db.refresh(patrol)
    return patrol


@router.put("/patrol/{patrol_id}", response_model=PatrolLogResponse)
async def update_patrol(
    patrol_id: int,
    patrol_data: PatrolLogUpdate,
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """
    Update a patrol log.

    Args:
        patrol_id: Patrol ID
        patrol_data: Update data
        db: Database session

    Returns:
        Updated PatrolLogResponse
    """
    result = await db.execute(select(PatrolLog).where(PatrolLog.id == patrol_id))
    patrol = result.scalar_one_or_none()

    if not patrol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patrol log not found",
        )

    for field, value in patrol_data.model_dump(exclude_unset=True).items():
        setattr(patrol, field, value)

    await db.commit()
    await db.refresh(patrol)
    return patrol


@router.get("/patrol", response_model=List[PatrolLogResponse])
async def list_patrols(
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """
    List patrol logs.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List of PatrolLogResponse objects
    """
    result = await db.execute(
        select(PatrolLog).order_by(PatrolLog.patrol_time.desc()).offset(skip).limit(limit)
    )
    patrols = result.scalars().all()
    return patrols
