"""
Celery background tasks for communications and imports.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import structlog
from sqlalchemy import select

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.session import _get_session_factory
from app.models.communications import CommunicationsMessage
from app.models.user import User
from app.services.email import EmailService
from app.services.notifications import Event, SMSNotification

logger = structlog.get_logger()


def _run_async(coro):
    return asyncio.run(coro)


@celery_app.task(name="communications.dispatch_message")
def dispatch_communication_message(message_id: int) -> dict:
    """Deliver a queued communications message via email or SMS."""
    result: dict = _run_async(_dispatch_communication_message(message_id))
    return result


async def _dispatch_communication_message(message_id: int) -> dict:
    session_factory = _get_session_factory()
    async with session_factory() as db:
        message = await db.get(CommunicationsMessage, message_id)
        if not message:
            return {"success": False, "error": "Message not found"}

        recipient = await db.get(User, message.recipient_id)
        if not recipient:
            message.status = "failed"
            message.error_message = "Recipient not found"
            await db.commit()
            return {"success": False, "error": "Recipient not found"}

        email_service = EmailService()
        sms_service = SMSNotification(
            twilio_sid=settings.TWILIO_ACCOUNT_SID or None,
            twilio_token=settings.TWILIO_AUTH_TOKEN or None,
        )

        success = False
        error_message = None

        try:
            if message.channel == "email":
                if not recipient.email:
                    raise ValueError("Recipient has no email address")
                success = await email_service.send_email(
                    email=recipient.email,
                    subject=message.subject or "Estate Manager Notification",
                    body=message.content,
                )
            elif message.channel == "sms":
                if not recipient.phone:
                    raise ValueError("Recipient has no phone number")
                success = await sms_service.notify(
                    Event(
                        event_type=message.message_type,
                        data={"content": message.content},
                        recipient=recipient.phone,
                    )
                )
            elif message.channel in {"whatsapp", "in_app"}:
                # WhatsApp/in-app delivery can be added later; mark as sent for now.
                success = True
            else:
                raise ValueError(f"Unsupported channel: {message.channel}")
        except Exception as exc:
            error_message = str(exc)
            logger.error(
                "communication_dispatch_failed", message_id=message_id, error=error_message
            )

        message.status = "sent" if success else "failed"
        message.sent_at = datetime.now(timezone.utc) if success else None
        message.error_message = error_message
        message.retry_count = (message.retry_count or 0) + 1
        await db.commit()

        return {"success": success, "message_id": message_id, "error": error_message}


__all__ = ["dispatch_communication_message"]
