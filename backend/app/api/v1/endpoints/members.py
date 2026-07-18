"""Member endpoints."""

from typing import Any, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import oauth2_scheme, decode_token
from app.db.session import get_db
from app.models.member import Member
from app.models.user import User
from app.schemas.member import (
    MemberCreate,
    MemberUpdate,
    MemberResponse,
    MemberDetailResponse,
)

router = APIRouter()


@router.get("/", response_model=List[MemberResponse])
async def get_members(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Get all members."""
    result = await db.execute(select(Member).offset(skip).limit(limit))
    members = result.scalars().all()
    return [MemberResponse.from_orm(m) for m in members]


@router.get("/{member_id}", response_model=MemberDetailResponse)
async def get_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Get member by ID."""
    result = await db.execute(select(Member).where(Member.id == member_id))
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )

    return MemberDetailResponse.from_orm(member)


@router.post("/", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def create_member(
    member_data: MemberCreate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Create a new member."""
    # Check if user exists
    result = await db.execute(select(User).where(User.id == member_data.id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Check if member already exists
    result = await db.execute(select(Member).where(Member.id == member_data.id))
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Member already exists for this user",
        )

    # Create member
    member = Member(
        id=member_data.id,
        member_number=member_data.member_number,
        id_number=member_data.id_number,
        kra_pin=member_data.kra_pin,
        address=member_data.address,
        emergency_contact=member_data.emergency_contact,
        family_members=member_data.family_members,
        vehicles=member_data.vehicles,
        membership_start=member_data.membership_start,
        status=member_data.status,
    )

    db.add(member)
    await db.commit()
    await db.refresh(member)

    return MemberResponse.from_orm(member)


@router.put("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: UUID,
    member_data: MemberUpdate,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Any:
    """Update member data."""
    result = await db.execute(select(Member).where(Member.id == member_id))
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )

    # Update fields
    for field, value in member_data.dict(exclude_unset=True).items():
        if hasattr(member, field):
            setattr(member, field, value)

    await db.commit()
    await db.refresh(member)

    return MemberResponse.from_orm(member)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> None:
    """Delete a member."""
    result = await db.execute(select(Member).where(Member.id == member_id))
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )

    await db.delete(member)
    await db.commit()