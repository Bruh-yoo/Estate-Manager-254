"""Contribution endpoints."""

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

router = APIRouter()


@router.get("/", response_model=List[ContributionResponse])
async def get_contributions(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Get all contributions."""
    result = await db.execute(select(Contribution).offset(skip).limit(limit))
    contributions = result.scalars().all()
    return [ContributionResponse.from_orm(c) for c in contributions]


@router.get("/{contribution_id}", response_model=ContributionResponse)
async def get_contribution(
    contribution_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Get contribution by ID."""
    result = await db.execute(
        select(Contribution).where(Contribution.id == contribution_id)
    )
    contribution = result.scalar_one_or_none()

    if not contribution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )

    return ContributionResponse.from_orm(contribution)


@router.post("/", response_model=ContributionResponse, status_code=status.HTTP_201_CREATED)
async def create_contribution(
    contribution_data: ContributionCreate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Create a new contribution."""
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

    return ContributionResponse.from_orm(contribution)


@router.put("/{contribution_id}", response_model=ContributionResponse)
async def update_contribution(
    contribution_id: int,
    contribution_data: ContributionUpdate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Update contribution data."""
    result = await db.execute(
        select(Contribution).where(Contribution.id == contribution_id)
    )
    contribution = result.scalar_one_or_none()

    if not contribution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contribution not found",
        )

    # Update fields
    for field, value in contribution_data.dict(exclude_unset=True).items():
        if hasattr(contribution, field):
            setattr(contribution, field, value)

    await db.commit()
    await db.refresh(contribution)

    return ContributionResponse.from_orm(contribution)


@router.delete("/{contribution_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contribution(
    contribution_id: int,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> None:
    """Delete a contribution."""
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