"""
Email service for Estate Manager.

Handles sending transactional emails including password resets,
notifications, and reports.
"""

from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage
from typing import Any, Optional

import structlog

from app.core.config import settings

logger = structlog.get_logger()


class EmailService:
    """Service for sending emails."""

    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD
        self.from_email = settings.EMAIL_FROM or settings.SMTP_USER

    def _smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.from_email)

    def _send_sync(self, email: str, subject: str, body: str) -> bool:
        if not self._smtp_configured():
            logger.warning("email_skipped_smtp_not_configured", recipient=email, subject=subject)
            return False

        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = self.from_email
        message["To"] = email
        message.set_content(body)

        with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30) as smtp:
            if self.smtp_user and self.smtp_password:
                smtp.starttls()
                smtp.login(self.smtp_user, self.smtp_password)
            smtp.send_message(message)

        logger.info("email_sent", recipient=email, subject=subject)
        return True

    async def send_email(
        self,
        email: str,
        subject: str,
        body: str,
        template_name: Optional[str] = None,
        context: Optional[dict[str, Any]] = None,
    ) -> bool:
        """Send an email via SMTP when configured."""
        logger.info(
            "email_send_attempt",
            recipient=email,
            subject=subject,
            template=template_name,
        )
        return await asyncio.to_thread(self._send_sync, email, subject, body)

    async def send_password_reset(
        self,
        email: str,
        name: str,
        reset_link: str,
    ) -> bool:
        """Send password reset email."""
        return await self.send_email(
            email=email,
            subject="Reset Your Estate Manager Password",
            body=(
                f"Hello {name},\n\n"
                f"Click the link below to reset your password:\n{reset_link}\n\n"
                "If you did not request this, ignore this email."
            ),
            template_name="password_reset",
            context={"name": name, "reset_link": reset_link},
        )
