"""
Communications domain models - Messages, templates, delivery tracking.

Domain: Communications/Messaging
Tables:
  - communications_messages: Individual messages
  - communications_templates: Message templates
  - communications_delivery_logs: Delivery tracking
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Boolean, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class CommunicationsMessage(Base):
    """Communication message - email, SMS, WhatsApp, in-app."""

    __tablename__ = "communications_messages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    recipient_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    message_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # alert, notification, announcement, reminder

    channel: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # email, sms, whatsapp, in_app

    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[str] = mapped_column(
        String(20), default="draft", index=True
    )  # draft, queued, sent, delivered, failed, read

    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    delivery_logs: Mapped[list["CommunicationsDeliveryLog"]] = relationship(
        "CommunicationsDeliveryLog", back_populates="message", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_message_recipient_status", "recipient_id", "status"),
        Index("idx_message_channel_status", "channel", "status"),
    )

    def __repr__(self) -> str:
        return f"<CommunicationsMessage {self.id}: {self.channel}>"


class CommunicationsTemplate(Base):
    """Message template."""

    __tablename__ = "communications_templates"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    estate_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)

    template_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # payment_reminder, maintenance_alert, etc.

    channel: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # email, sms, whatsapp

    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)  # With {{placeholders}}

    created_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<CommunicationsTemplate {self.name}>"


class CommunicationsDeliveryLog(Base):
    """Delivery attempt log."""

    __tablename__ = "communications_delivery_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    message_id: Mapped[int] = mapped_column(
        ForeignKey("communications_messages.id", ondelete="CASCADE"), nullable=False, index=True
    )

    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    delivered: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )
    response_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    response_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    message: Mapped[CommunicationsMessage] = relationship(
        "CommunicationsMessage", back_populates="delivery_logs"
    )

    def __repr__(self) -> str:
        status = "✓" if self.delivered else "✗"
        return f"<CommunicationsDeliveryLog {status}: Attempt {self.attempt_number}>"
