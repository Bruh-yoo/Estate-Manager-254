"""
Contribution endpoints.

This module provides the Contribution API endpoints:
- GET /contributions - List all contributions (with pagination)
- GET /contributions/{id} - Get contribution by ID
- POST /contributions - Create a new contribution
- PUT /contributions/{id} - Update contribution data
- DELETE /contributions/{id} - Delete a contribution

All endpoints require authentication via JWT token and appropriate permissions.
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    apply_estate_filter,
    assert_owner_or_privileged,
    assert_same_estate,
    get_current_user,
    get_request_estate_id,
    is_privileged,
    require_permissions,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.finance import (
    ContributionCreate,
    ContributionResponse,
    ContributionUpdate,
)
from app.services.audit import AuditService
from app.services.contribution import ContributionService

# Create router for contribution endpoints
router = APIRouter()


@router.get("", response_model=list[ContributionResponse])
async def get_contributions(
    request: Request,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    estate_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: list[str] = Depends(require_permissions("contributions:read")),
) -> Any:
    """
    Get all contributions.

    Tenant isolation: scoped to the caller's estate. Superadmins may pass
    ``?estate_id=``; other callers cannot cross estates.
    """
    from sqlalchemy import select as _select

    from app.models.finance import Contribution as _Contribution

    _ = (_perms, estate_id)
    scope = get_request_estate_id(request, current_user)
    query = _select(_Contribution)
    query = apply_estate_filter(query, _Contribution, scope)
    if not is_privileged(current_user):
        query = query.where(_Contribution.member_id == current_user.id)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    contributions = list(result.scalars().all())
    return [ContributionResponse.model_validate(c) for c in contributions]


@router.get("/{contribution_id}", response_model=ContributionResponse)
async def get_contribution(
    contribution_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("contributions:read")),
) -> Any:
    """
    Get contribution by ID.

    BOLA: non-privileged callers may only read their own contributions.

    Returns details about a specific contribution.
    Requires 'contributions:read' permission.

    Args:
        contribution_id: Integer ID of the contribution
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Returns:
        ContributionResponse with contribution details

    Raises:
        HTTPException: 404 if contribution not found
    """
    service = ContributionService(db)
    contribution = await service.get_by_id(contribution_id)

    if not contribution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )

    assert_owner_or_privileged(current_user, [getattr(contribution, "member_id", None)])
    assert_same_estate(current_user, getattr(contribution, "estate_id", None))
    return ContributionResponse.model_validate(contribution)


@router.post("", response_model=ContributionResponse, status_code=status.HTTP_201_CREATED)
async def create_contribution(
    contribution_data: ContributionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("contributions:manage")),
) -> Any:
    """
    Create a new contribution.

    Creates a contribution record for a member.
    Contributions represent amounts owed by members.
    Requires 'contributions:manage' permission.

    Args:
        contribution_data: Contribution creation data
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Returns:
        ContributionResponse with created contribution
    """
    service = ContributionService(db)

    try:
        data = contribution_data.model_dump()
        if data.get("estate_id") is not None:
            assert_same_estate(current_user, data["estate_id"])
        else:
            scope = getattr(current_user, "estate_id", None)
            if scope is None:
                member = getattr(current_user, "member", None)
                scope = getattr(member, "estate_id", None) if member is not None else None
            if scope is not None:
                data["estate_id"] = scope
            else:
                data.pop("estate_id", None)
        from app.schemas.finance import ContributionCreate as _ContributionCreate

        contribution = await service.create(_ContributionCreate(**data))
        await AuditService.log_safe(
            db,
            action="contribution.created",
            user_id=current_user.id,
            resource_type="contribution",
            resource_id=str(getattr(contribution, "id", "")),
            estate_id=getattr(contribution, "estate_id", None),
        )
        await db.commit()
        return ContributionResponse.model_validate(contribution)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=type(e).__name__,
        ) from e


@router.put("/{contribution_id}", response_model=ContributionResponse)
async def update_contribution(
    contribution_id: int,
    contribution_data: ContributionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("contributions:manage")),
) -> Any:
    """
    Update contribution data.

    Updates only the fields provided in the request.
    Requires 'contributions:manage' permission.

    Args:
        contribution_id: Integer ID of the contribution
        contribution_data: Contribution update data
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Returns:
        ContributionResponse with updated contribution

    Raises:
        HTTPException: 404 if contribution not found
    """
    service = ContributionService(db)
    existing = await service.get_by_id(contribution_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )
    # BOLA & tenant isolation: only the owner or same-estate privileged role may update.
    assert_owner_or_privileged(current_user, [getattr(existing, "member_id", None)])
    assert_same_estate(current_user, getattr(existing, "estate_id", None))
    contribution = await service.update(contribution_id, contribution_data)

    if not contribution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )

    await AuditService.log_safe(
        db,
        action="contribution.updated",
        user_id=current_user.id,
        resource_type="contribution",
        resource_id=str(contribution_id),
        new_values=contribution_data.model_dump(exclude_unset=True),
        estate_id=getattr(contribution, "estate_id", None),
    )
    await db.commit()
    return ContributionResponse.model_validate(contribution)


@router.delete("/{contribution_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contribution(
    contribution_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: list[str] = Depends(require_permissions("contributions:manage")),
) -> None:
    """
    Delete a contribution.

    Removes the contribution record from the system.
    Requires 'contributions:manage' permission.

    Args:
        contribution_id: Integer ID of the contribution
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Raises:
        HTTPException: 404 if contribution not found
    """
    service = ContributionService(db)
    existing = await service.get_by_id(contribution_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )
    # BOLA & tenant isolation: only the owner or same-estate privileged role may delete.
    assert_owner_or_privileged(current_user, [getattr(existing, "member_id", None)])
    assert_same_estate(current_user, getattr(existing, "estate_id", None))
    deleted = await service.delete(contribution_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )

    await AuditService.log_safe(
        db,
        action="contribution.deleted",
        user_id=current_user.id,
        resource_type="contribution",
        resource_id=str(contribution_id),
        estate_id=getattr(existing, "estate_id", None),
        risk_score=0.4,
    )
    await db.commit()
