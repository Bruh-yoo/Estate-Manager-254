"""
Contribution endpoints.

This module provides the Contribution API endpoints:
- GET /contributions - List all contributions (with pagination)
- GET /contributions/{id} - Get contribution by ID
- POST /contributions - Create a new contribution
- PUT /contributions/{id} - Update contribution data
- DELETE /contributions/{id} - Delete a contribution

All endpoints require authentication via JWT token.
"""

from typing import Any, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import oauth2_scheme
from app.db.session import get_db
from app.models.finance import Contribution, ContributionPlan
from app.schemas.finance import (
    ContributionCreate,
    ContributionUpdate,
    ContributionResponse,
)

# Create router for contribution endpoints
router = APIRouter()


@router.get("/", response_model=List[ContributionResponse])
async def get_contributions(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Get all contributions.
    
    Returns a paginated list of all contribution records.
    
    Args:
        skip: Number of records to skip (for pagination)
        limit: Maximum number of records to return
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        List of ContributionResponse objects
    """
    result = await db.execute(select(Contribution).offset(skip).limit(limit))
    contributions = result.scalars().all()
    return [ContributionResponse.model_validate(c) for c in contributions]


@router.get("/{contribution_id}", response_model=ContributionResponse)
async def get_contribution(
    contribution_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Get contribution by ID.
    
    Returns details about a specific contribution.
    
    Args:
        contribution_id: Integer ID of the contribution
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        ContributionResponse with contribution details
        
    Raises:
        HTTPException: 404 if contribution not found
    """
    result = await db.execute(
        select(Contribution).where(Contribution.id == contribution_id)
    )
    contribution = result.scalar_one_or_none()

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
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Create a new contribution.
    
    Creates a contribution record for a member.
    Contributions represent amounts owed by members.
    
    Args:
        contribution_data: Contribution creation data
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        ContributionResponse with created contribution
    """
    contribution = Contribution(
        plan_id=contribution_data.plan_id,
        plot_id=contribution_data.plot_id,
        member_id=contribution_data.member_id,
        due_date=contribution_data.due_date,
        amount_due=contribution_data.amount_due,
        amount_paid=contribution_data.amount_paid,
        status=contribution_data.status,
        reference_number=contribution_data.reference_number,
    )

    db.add(contribution)
    await db.commit()
    await db.refresh(contribution)

    return ContributionResponse.model_validate(contribution)


@router.put("/{contribution_id}", response_model=ContributionResponse)
async def update_contribution(
    contribution_id: int,
    contribution_data: ContributionUpdate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """
    Update contribution data.
    
    Updates only the fields provided in the request.
    
    Args:
        contribution_id: Integer ID of the contribution
        contribution_data: Contribution update data
        db: Database session
        token: JWT token (validated but not used)
        
    Returns:
        ContributionResponse with updated contribution
        
    Raises:
        HTTPException: 404 if contribution not found
    """
    result = await db.execute(
        select(Contribution).where(Contribution.id == contribution_id)
    )
    contribution = result.scalar_one_or_none()

    if not contribution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )

    # Update fields that were set in the request
    for field, value in contribution_data.model_dump(exclude_unset=True).items():
        if hasattr(contribution, field):
            setattr(contribution, field, value)

    await db.commit()
    await db.refresh(contribution)

    return ContributionResponse.model_validate(contribution)


@router.delete("/{contribution_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contribution(
    contribution_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> None:
    """
    Delete a contribution.
    
    Removes the contribution record from the system.
    
    Args:
        contribution_id: Integer ID of the contribution
        db: Database session
        token: JWT token (validated but not used)
        
    Raises:
        HTTPException: 404 if contribution not found
    """
    result = await db.execute(
        select(Contribution).where(Contribution.id == contribution_id)
    )
    contribution = result.scalar_one_or_none()

    if not contribution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )

    await db.delete(contribution)
    await db.commit()