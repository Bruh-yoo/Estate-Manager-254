"""
Communications API endpoints.
"""

from typing import Any, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    get_caller_estate_id,
    get_current_user,
    require_roles,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.combined_modules import (
    CommunicationsMessageCreate,
    CommunicationsMessageResponse,
    CommunicationsTemplateCreate,
    CommunicationsTemplateResponse,
)
from app.services.combined_services import DomainServicesHub

router = APIRouter(
    dependencies=[Depends(require_roles("admin", "board", "superadmin"))]
)


@router.post("/send", response_model=CommunicationsMessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    data: CommunicationsMessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Send a multi-channel message."""
    service = DomainServicesHub(db)
    message = await service.send_message(
        recipient_id=data.recipient_id,
        sender_id=current_user.id,
        message_type=data.message_type,
        channel=data.channel,
        content=data.content,
        subject=data.subject,
        estate_id=get_caller_estate_id(current_user),
    )
    await db.commit()

    try:
        from app.services.tasks import dispatch_communication_message

        dispatch_communication_message.delay(message.id)
    except Exception:
        # Celery may be unavailable in local dev; message remains queued in DB.
        pass

    return message


@router.get("/messages", response_model=dict)
async def list_messages(
    recipient_id: Optional[UUID] = Query(None),
    status: Optional[str] = Query(None),
    channel: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """List sent messages."""
    service = DomainServicesHub(db)
    messages, total = await service.list_messages(
        recipient_id=recipient_id,
        status=status,
        channel=channel,
        skip=skip,
        limit=limit,
        estate_id=get_caller_estate_id(current_user),
    )
    return {
        "items": messages,
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.post("/templates", response_model=CommunicationsTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_template(
    data: CommunicationsTemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Create a message template."""
    service = DomainServicesHub(db)
    template = await service.create_template(
        name=data.name,
        template_type=data.template_type,
        channel=data.channel,
        content=data.content,
        user_id=current_user.id,
        subject=data.subject,
        estate_id=get_caller_estate_id(current_user),
    )
    await db.commit()
    return template
