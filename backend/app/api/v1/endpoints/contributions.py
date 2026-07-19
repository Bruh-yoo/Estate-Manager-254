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

from typing import Any, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.finance import (
    ContributionCreate,
    ContributionUpdate,
    ContributionResponse,
)
from app.services.contribution import ContributionService

# Create router for contribution endpoints
router = APIRouter()


@router.get("/", response_model=List[ContributionResponse])
async def get_contributions(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("contributions:read")),
) -> Any:
    """
    Get all contributions.
    
    Returns a paginated list of all contribution records.
    Requires 'contributions:read' permission.
    
    Args:
        skip: Number of records to skip (for pagination)
        limit: Maximum number of records to return
        db: Database session
        current_user: Authenticated user (loaded from JWT token)
        
    Returns:
        List of ContributionResponse objects
    """
    service = ContributionService(db)
    contributions = await service.get_all(skip=skip, limit=limit)
    return [ContributionResponse.model_validate(c) for c in contributions]


@router.get("/{contribution_id}", response_model=ContributionResponse)
async def get_contribution(
    contribution_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("contributions:read")),
) -> Any:
    """
    Get contribution by ID.
    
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

    return ContributionResponse.model_validate(contribution)


@router.post("/", response_model=ContributionResponse, status_code=status.HTTP_201_CREATED)
async def create_contribution(
    contribution_data: ContributionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("contributions:manage")),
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
        contribution = await service.create(contribution_data)
        return ContributionResponse.model_validate(contribution)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.put("/{contribution_id}", response_model=ContributionResponse)
async def update_contribution(
    contribution_id: int,
    contribution_data: ContributionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("contributions:manage")),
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
    contribution = await service.update(contribution_id, contribution_data)

    if not contribution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )

    return ContributionResponse.model_validate(contribution)


@router.delete("/{contribution_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contribution(
    contribution_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("contributions:manage")),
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
    deleted = await service.delete(contribution_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )