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

from app.core.deps import (
    apply_optional_estate_scope,
    assert_same_estate,
    get_current_user,
    require_roles,
    resolve_write_estate_id,
)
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
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """List CCTV cameras scoped to caller estate."""
    query = apply_optional_estate_scope(select(Camera), Camera, current_user)
    result = await db.execute(query.offset(skip).limit(limit).order_by(Camera.name))
    cameras = result.scalars().all()
    return cameras


@router.post("/cameras", response_model=CameraResponse)
async def create_camera(
    camera_data: CameraCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Create a new CCTV camera."""
    payload = camera_data.model_dump()
    payload["estate_id"] = resolve_write_estate_id(current_user, payload.get("estate_id"))
    camera = Camera(**payload)
    db.add(camera)
    await db.commit()
    await db.refresh(camera)
    return camera


@router.get("/cameras/{camera_id}", response_model=CameraResponse)
async def get_camera(
    camera_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Get a specific camera by ID."""
    result = await db.execute(select(Camera).where(Camera.id == camera_id))
    camera = result.scalar_one_or_none()

    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )
    assert_same_estate(current_user, getattr(camera, "estate_id", None))

    return camera


@router.put("/cameras/{camera_id}", response_model=CameraResponse)
async def update_camera(
    camera_id: int,
    camera_data: CameraUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Update a CCTV camera."""
    result = await db.execute(select(Camera).where(Camera.id == camera_id))
    camera = result.scalar_one_or_none()

    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )
    assert_same_estate(current_user, getattr(camera, "estate_id", None))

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
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = None,
    severity: Optional[str] = None,
) -> Any:
    """List security incidents scoped to caller estate."""
    query = apply_optional_estate_scope(select(SecurityIncident), SecurityIncident, current_user)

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
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Report a new security incident."""
    payload = incident_data.model_dump()
    payload["estate_id"] = resolve_write_estate_id(current_user, payload.get("estate_id"))
    incident = SecurityIncident(
        **payload,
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
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Get a specific security incident."""
    result = await db.execute(select(SecurityIncident).where(SecurityIncident.id == incident_id))
    incident = result.scalar_one_or_none()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )
    assert_same_estate(current_user, getattr(incident, "estate_id", None))

    return incident


@router.put("/incidents/{incident_id}", response_model=SecurityIncidentResponse)
async def update_incident(
    incident_id: int,
    incident_data: SecurityIncidentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Update a security incident."""
    result = await db.execute(select(SecurityIncident).where(SecurityIncident.id == incident_id))
    incident = result.scalar_one_or_none()

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )
    assert_same_estate(current_user, getattr(incident, "estate_id", None))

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
    payload["estate_id"] = resolve_write_estate_id(current_user, payload.get("estate_id"))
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
    assert_same_estate(current_user, getattr(entry, "estate_id", None))

    entry.exit_time = checkout_data.exit_time
    await db.commit()
    await db.refresh(entry)
    return entry


@router.get("/gate/entries", response_model=List[GateEntryResponse])
async def list_gate_entries(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """List gate entries scoped to caller estate."""
    query = apply_optional_estate_scope(select(GateEntry), GateEntry, current_user)
    result = await db.execute(
        query.order_by(GateEntry.entry_time.desc()).offset(skip).limit(limit)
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
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Create a new patrol log entry."""
    payload = patrol_data.model_dump()
    payload["estate_id"] = resolve_write_estate_id(current_user, payload.get("estate_id"))
    patrol = PatrolLog(**payload)
    db.add(patrol)
    await db.commit()
    await db.refresh(patrol)
    return patrol


@router.put("/patrol/{patrol_id}", response_model=PatrolLogResponse)
async def update_patrol(
    patrol_id: int,
    patrol_data: PatrolLogUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
) -> Any:
    """Update a patrol log."""
    result = await db.execute(select(PatrolLog).where(PatrolLog.id == patrol_id))
    patrol = result.scalar_one_or_none()

    if not patrol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patrol log not found",
        )
    assert_same_estate(current_user, getattr(patrol, "estate_id", None))

    for field, value in patrol_data.model_dump(exclude_unset=True).items():
        setattr(patrol, field, value)

    await db.commit()
    await db.refresh(patrol)
    return patrol


@router.get("/patrol", response_model=List[PatrolLogResponse])
async def list_patrols(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_roles("security", "admin", "superadmin")),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """List patrol logs scoped to caller estate."""
    query = apply_optional_estate_scope(select(PatrolLog), PatrolLog, current_user)
    result = await db.execute(
        query.order_by(PatrolLog.patrol_time.desc()).offset(skip).limit(limit)
    )
    patrols = result.scalars().all()
    return patrols
