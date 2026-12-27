"""
Property endpoints.

This module provides the Property API endpoints:
- GET /properties - List all plots (with pagination)
- GET /properties/{id} - Get plot by ID
- POST /properties - Create a new plot
- PUT /properties/{id} - Update plot data
- DELETE /properties/{id} - Delete a plot

All endpoints require authentication via JWT token and appropriate permissions.
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.plot_serializers import plot_detail_response, plot_response
from app.core.deps import (
    apply_optional_estate_scope,
    assert_same_estate,
    get_current_user,
    require_permissions,
    resolve_write_estate_id,
)
from app.db.session import get_db
from app.models.property import Plot, PlotOwner
from app.models.user import User
from app.schemas.property import (
    PlotCreate,
    PlotDetailResponse,
    PlotResponse,
    PlotUpdate,
)
from app.services.audit import AuditService
from app.services.property import PropertyService

# Create router for property endpoints
router = APIRouter()


@router.get("", response_model=list[PlotResponse])
async def get_plots(
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("properties:read")),
) -> Any:
    """
    Get plots.

    Staff (admin/finance/board/superadmin) see the estate inventory.
    Members only see plots they own.
    """
    role_names = {ur.role.name for ur in (current_user.roles or []) if ur.role}
    staff = role_names & {"superadmin", "admin", "finance", "board"}
    if staff:
        query = apply_optional_estate_scope(select(Plot), Plot, current_user)
        result = await db.execute(query.offset(skip).limit(limit))
        plots = list(result.scalars().all())
        return [plot_response(p) for p in plots]

    owned = await db.execute(
        select(PlotOwner.plot_id).where(PlotOwner.member_id == current_user.id)
    )
    plot_ids = [row[0] for row in owned.all()]
    if not plot_ids:
        return []
    result = await db.execute(select(Plot).where(Plot.id.in_(plot_ids)).offset(skip).limit(limit))
    return [plot_response(p) for p in result.scalars().all()]


@router.get("/{plot_id}", response_model=PlotDetailResponse)
async def get_plot(
    plot_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Get plot by ID.

    Returns detailed information about a specific property.
    Allows owners to view their own property, or admins with 'properties:read'.
    """
    service = PropertyService(db)
    plot = await service.get_plot_by_id(plot_id)

    if not plot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    # Authorization: Owner or 'properties:read' permission
    from app.services.user import UserService

    user_service = UserService(db)
    permissions = await user_service.get_user_permissions(current_user.id)

    is_owner = await service.is_owner(plot_id, current_user.id)

    if not is_owner and "properties:read" not in permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this property",
        )
    if not is_owner:
        assert_same_estate(current_user, getattr(plot, "estate_id", None))

    return plot_detail_response(plot)


@router.post("", response_model=PlotResponse, status_code=status.HTTP_201_CREATED)
async def create_plot(
    plot_data: PlotCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("properties:manage")),
) -> Any:
    """
    Create a new plot.

    Creates a new property record in the system.
    Requires 'properties:manage' permission.

    Args:
        plot_data: Plot creation data
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Returns:
        PlotResponse with created plot
    """
    service = PropertyService(db)

    try:
        plot = await service.create_plot(plot_data, commit=False)
        plot.estate_id = resolve_write_estate_id(
            current_user, getattr(plot_data, "estate_id", None)
        )
        await db.flush()
        await AuditService.log_safe(
            db,
            action="property.created",
            user_id=current_user.id,
            resource_type="plot",
            resource_id=str(plot.id),
            new_values={"plot_number": getattr(plot, "plot_number", None)},
            estate_id=plot.estate_id,
        )
        await db.commit()
        await db.refresh(plot)
        return plot_response(plot)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=type(e).__name__,
        ) from e


@router.put("/{plot_id}", response_model=PlotResponse)
async def update_plot(
    plot_id: int,
    plot_data: PlotUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("properties:manage")),
) -> Any:
    """
    Update plot data.

    Updates only the fields provided in the request.
    Requires 'properties:manage' permission.

    Args:
        plot_id: Integer ID of the plot to update
        plot_data: Plot update data
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Returns:
        PlotResponse with updated plot

    Raises:
        HTTPException: 404 if plot not found
    """
    service = PropertyService(db)
    existing = await service.get_plot_by_id(plot_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )
    assert_same_estate(current_user, getattr(existing, "estate_id", None))
    plot = await service.update_plot(plot_id, plot_data)

    if not plot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    await AuditService.log_safe(
        db,
        action="property.updated",
        user_id=current_user.id,
        resource_type="plot",
        resource_id=str(plot_id),
        new_values=plot_data.model_dump(exclude_unset=True),
        estate_id=getattr(plot, "estate_id", None),
    )
    await db.commit()
    return plot_response(plot)


@router.delete("/{plot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_plot(
    plot_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("properties:manage")),
) -> None:
    """
    Delete a plot.

    Removes the property record from the system.
    Requires 'properties:manage' permission.

    Args:
        plot_id: Integer ID of the plot to delete
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Raises:
        HTTPException: 404 if plot not found
    """
    service = PropertyService(db)
    existing = await service.get_plot_by_id(plot_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )
    assert_same_estate(current_user, getattr(existing, "estate_id", None))
    deleted = await service.delete_plot(plot_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plot not found",
        )

    await AuditService.log_safe(
        db,
        action="property.deleted",
        user_id=current_user.id,
        resource_type="plot",
        resource_id=str(plot_id),
        estate_id=getattr(existing, "estate_id", None),
        risk_score=0.4,
    )
    await db.commit()
