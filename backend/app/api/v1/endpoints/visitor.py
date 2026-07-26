"""
Visitor Management API endpoints.
"""

from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.combined_modules import (
    VisitorRegistrationCreate,
    VisitorRegistrationResponse,
    VisitorCheckInOut,
    VisitorLogResponse,
)
from app.services.combined_services import DomainServicesHub

router = APIRouter()


@router.post("/register", response_model=VisitorRegistrationResponse, status_code=status.HTTP_201_CREATED)
async def register_visitor(
    data: VisitorRegistrationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Register a new visitor."""
    service = DomainServicesHub(db)
    # Using currently logged in user as host for simplicity in this stub
    registration = await service.register_visitor(
        visitor_name=data.visitor_name,
        purpose=data.purpose,
        host_member_id=current_user.id,  # Assume User ID can be used as host_member_id
        expected_check_in=data.expected_check_in,
        expected_check_out=data.expected_check_out,
        user_id=current_user.id,
        visitor_phone=data.visitor_phone,
    )
    await db.commit()
    return registration


@router.post("/{registration_id}/check-in", response_model=VisitorLogResponse)
async def check_in_visitor(
    registration_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Check in a visitor."""
    service = DomainServicesHub(db)
    log = await service.check_in_visitor(registration_id, current_user.id)
    await db.commit()
    return log


@router.post("/{registration_id}/check-out", response_model=VisitorLogResponse)
async def check_out_visitor(
    registration_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Check out a visitor."""
    service = DomainServicesHub(db)
    log = await service.check_out_visitor(registration_id, current_user.id)
    await db.commit()
    return log
