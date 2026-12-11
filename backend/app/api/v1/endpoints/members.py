"""
Member endpoints.

This module provides the Member API endpoints:
- GET /members - List all members (with pagination)
- GET /members/{id} - Get member by ID
- POST /members - Create a new member
- PUT /members/{id} - Update member data
- DELETE /members/{id} - Delete a member

All endpoints require authentication via JWT token and appropriate permissions.
"""

from typing import Any, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    apply_estate_filter,
    assert_same_estate,
    get_current_user,
    get_request_estate_id,
    require_permissions,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.member import (
    MemberCreate,
    MemberUpdate,
    MemberResponse,
    MemberDetailResponse,
)
from app.services.audit import AuditService
from app.services.member import MemberService

# Create router for member endpoints
router = APIRouter()


def _excel_profile(member) -> dict:
    contact = member.emergency_contact if isinstance(member.emergency_contact, dict) else {}
    workbook = contact.get("excel_workbook")
    return workbook if isinstance(workbook, dict) else {}


def _member_response(member) -> MemberResponse:
    """Build member response including linked user profile fields."""
    response = MemberResponse.model_validate(member)
    user = getattr(member, "user", None)
    if user:
        response.first_name = user.first_name
        response.last_name = user.last_name
        response.email = user.email
        response.phone = user.phone
    profile = _excel_profile(member)
    response.occupancy_type = profile.get("occupancy_type")
    response.plot_zone = profile.get("zone")
    return response


def _member_detail_response(member) -> MemberDetailResponse:
    """Build detailed member response including profile and membership fields."""
    response = MemberDetailResponse.model_validate(member)
    user = getattr(member, "user", None)
    if user:
        response.first_name = user.first_name
        response.last_name = user.last_name
        response.email = user.email
        response.phone = user.phone
    return response


@router.get("", response_model=List[MemberResponse])
async def get_members(
    request: Request,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    estate_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _perms: List[str] = Depends(require_permissions("members:read")),
) -> Any:
    """
    Get all members.

    Tenant isolation: always scoped to the caller's estate. Superadmins may
    pass ``?estate_id=`` to select another estate; other callers cannot.

    Returns a paginated list of members in the caller's estate.
    Requires 'members:read' permission.
    """
    from sqlalchemy import select as _select

    from app.models.member import Member as _Member

    # estate_id is accepted for OpenAPI; scope comes from request + user
    _ = (_perms, estate_id)
    scope = get_request_estate_id(request, current_user)
    query = _select(_Member)
    query = apply_estate_filter(query, _Member, scope)
    # Residents must not enumerate the full roster — only staff/board.
    role_names = {ur.role.name for ur in (current_user.roles or []) if ur.role}
    staff_roster = role_names & {"superadmin", "admin", "finance", "board"}
    if not staff_roster:
        query = query.where(_Member.id == current_user.id)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    members = list(result.scalars().all())
    return [_member_response(m) for m in members]


@router.get("/{member_id}", response_model=MemberDetailResponse)
async def get_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Get member by ID.

    Returns detailed information about a specific member.
    Allows users to view their own profile, or admins with 'members:read'
    within the same estate.
    """
    service = MemberService(db)
    member = await service.get_by_id(member_id)

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )

    # Authorization: Owner or 'members:read' permission + same estate
    from app.services.user import UserService
    user_service = UserService(db)
    permissions = await user_service.get_user_permissions(current_user.id)

    if str(current_user.id) != str(member_id):
        if "members:read" not in permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view this profile",
            )
        assert_same_estate(current_user, getattr(member, "estate_id", None))

    return _member_detail_response(member)


@router.post("", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def create_member(
    member_data: MemberCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("members:manage")),
) -> Any:
    """
    Create a new member.

    Creates a member profile for an existing user.
    The user must exist and not already have a member profile.
    Requires 'members:manage' permission.

    Args:
        member_data: Member creation data
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Returns:
        MemberResponse with created member

    Raises:
        HTTPException: 404 if user not found
        HTTPException: 400 if member already exists
    """
    service = MemberService(db)

    try:
        member = await service.create(member_data, current_user)
        await AuditService.log_safe(
            db,
            action="member.created",
            user_id=current_user.id,
            resource_type="member",
            resource_id=str(member.id),
            new_values={"membership_number": getattr(member, "membership_number", None)},
            estate_id=getattr(member, "estate_id", None),
        )
        await db.commit()
        return _member_response(member)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=type(e).__name__,
        )


@router.put("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: UUID,
    member_data: MemberUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("members:manage")),
) -> Any:
    """
    Update member data.

    Updates only the fields provided in the request.
    Uses exclude_unset to only update provided fields.
    Requires 'members:manage' permission.

    Args:
        member_id: UUID of the member to update
        member_data: Member update data
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Returns:
        MemberResponse with updated member

    Raises:
        HTTPException: 404 if member not found
    """
    service = MemberService(db)
    existing = await service.get_by_id(member_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )
    assert_same_estate(current_user, getattr(existing, "estate_id", None))

    member = await service.update(member_id, member_data)

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )

    await AuditService.log_safe(
        db,
        action="member.updated",
        user_id=current_user.id,
        resource_type="member",
        resource_id=str(member_id),
        new_values=member_data.model_dump(exclude_unset=True),
        estate_id=getattr(member, "estate_id", None),
    )
    await db.commit()
    return _member_response(member)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: List[str] = Depends(require_permissions("members:manage")),
) -> None:
    """
    Delete a member.

    Removes the member profile. Note that this does not
    delete the associated user account.
    Requires 'members:manage' permission.

    Args:
        member_id: UUID of the member to delete
        db: Database session
        current_user: Authenticated user (loaded from JWT token)

    Raises:
        HTTPException: 404 if member not found
    """
    service = MemberService(db)
    existing = await service.get_by_id(member_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )
    assert_same_estate(current_user, getattr(existing, "estate_id", None))

    deleted = await service.delete(member_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )

    await AuditService.log_safe(
        db,
        action="member.deleted",
        user_id=current_user.id,
        resource_type="member",
        resource_id=str(member_id),
        estate_id=getattr(existing, "estate_id", None),
        risk_score=0.4,
    )
    await db.commit()
