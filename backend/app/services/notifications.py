"""
Notification observers for event-driven notifications.

This module provides the observer pattern for sending notifications
on various events (payment recorded, etc.).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional

import structlog

logger = structlog.get_logger()


@dataclass
class Event:
    """Base event class for notifications."""
    
    event_type: str
    data: dict
    recipient: Optional[str] = None


class NotificationObserver(ABC):
    """
    Abstract base class for notification observers.
    
    Each notification channel (email, SMS) implements this interface.
    """
    
    @abstractmethod
    async def notify(self, event: Event) -> bool:
        """
        Send notification for an event.
        
        Args:
            event: The event to notify about
            
        Returns:
            True if notification was sent successfully
        """
        pass


class EmailNotification(NotificationObserver):
    """
    Email notification observer.
    
    Sends email notifications via SMTP.
    """
    
    def __init__(self, smtp_host: str = "localhost", smtp_port: int = 587):
        """Initialize email notification with SMTP settings."""
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
    
    async def notify(self, event: Event) -> bool:
        """
        Send email notification.
        
        In production, this would send an actual email via SMTP.
        For now, it logs the notification.
        """
        if not event.recipient:
            logger.warning("No recipient for email notification", event_type=event.event_type)
            return False
        
        # In production, send email via SMTP
        # For now, just log
        logger.info(
            "email_notification_sent",
            event_type=event.event_type,
            recipient=event.recipient,
            data=event.data,
        )
        
        return True


class SMSNotification(NotificationObserver):
    """
    SMS notification observer.
    
    Sends SMS notifications via Twilio.
    """
    
    def __init__(self, twilio_sid: Optional[str] = None, twilio_token: Optional[str] = None):
        """Initialize SMS notification with Twilio settings."""
        self.twilio_sid = twilio_sid
        self.twilio_token = twilio_token
    
    async def notify(self, event: Event) -> bool:
        """
        Send SMS notification.
        
        In production, this would send an actual SMS via Twilio.
        For now, it logs the notification.
        """
        if not event.recipient:
            logger.warning("No recipient for SMS notification", event_type=event.event_type)
            return False
        
        # In production, send SMS via Twilio
        # For now, just log
        logger.info(
            "sms_notification_sent",
            event_type=event.event_type,
            recipient=event.recipient,
            data=event.data,
        )
        
        return True


class PushNotification(NotificationObserver):
    """
    Push notification observer.
    
    Sends push notifications via Firebase/Push service.
    """
    
    def __init__(self, firebase_key: str = ""):
        """Initialize push notification with Firebase settings."""
        self.firebase_key = firebase_key
    
    async def notify(self, event: Event) -> bool:
        """
        Send push notification.
        
        In production, this would send a push notification via Firebase.
        For now, it logs the notification.
        """
        if not event.recipient:
            logger.warning("No recipient for push notification", event_type=event.event_type)
            return False
        
        # In production, send push notification via Firebase
        # For now, just log
        logger.info(
            "push_notification_sent",
            event_type=event.event_type,
            recipient=event.recipient,
            data=event.data,
        )
        
        return True


class WhatsAppNotification(NotificationObserver):
    """
    WhatsApp notification observer.
    
    Sends WhatsApp notifications via WhatsApp Business API.
    """
    
    def __init__(self, api_key: str = "", api_url: str = ""):
        """Initialize WhatsApp notification with API settings."""
        self.api_key = api_key
        self.api_url = api_url
    
    async def notify(self, event: Event) -> bool:
        """
        Send WhatsApp notification.
        
        In production, this would send a WhatsApp message via the Business API.
        For now, it logs the notification.
        """
        if not event.recipient:
            logger.warning("No recipient for WhatsApp notification", event_type=event.event_type)
            return False
        
        # In production, send WhatsApp message via API
        # For now, just log
        logger.info(
            "whatsapp_notification_sent",
            event_type=event.event_type,
            recipient=event.recipient,
            data=event.data,
        )
        
        return True


class NotificationDispatcher:
    """
    Dispatcher for sending notifications to all observers.
    
    This is the subject in the observer pattern.
    Services call this to notify observers of events.
    """
    
    def __init__(self):
        """Initialize dispatcher with empty observer list."""
        self._observers: list[NotificationObserver] = []
    
    def add_observer(self, observer: NotificationObserver) -> None:
        """Add an observer to the dispatcher."""
        self._observers.append(observer)
    
    def remove_observer(self, observer: NotificationObserver) -> None:
        """Remove an observer from the dispatcher."""
        self._observers.remove(observer)
    
    async def dispatch(self, event: Event) -> list[bool]:
        """
        Dispatch event to all observers.
        
        Returns list of results from each observer.
        """
        results = []
        for observer in self._observers:
            try:
                result = await observer.notify(event)
                results.append(result)
            except Exception as e:
                logger.error(
                    "notification_error",
                    observer=observer.__class__.__name__,
                    error=str(e),
                )
                results.append(False)
        
        return results


# Global dispatcher instance
dispatcher = NotificationDispatcher()


async def notify_payment_recorded(payment: Any, member_email: str, member_phone: str) -> None:
    """
    Notify observers that a payment was recorded.
    
    This is a convenience function for services to call.
    """
    event = Event(
        event_type="payment_recorded",
        data={
            "payment_id": payment.id,
            "amount": str(payment.amount),
            "payment_method": payment.payment_method,
        },
        recipient=member_email,
    )
    
    # Add SMS observer for phone number
    sms_observer = SMSNotification()
    sms_event = Event(
        event_type="payment_recorded",
        data={
            "payment_id": payment.id,
            "amount": str(payment.amount),
        },
        recipient=member_phone,
    )
    
    # Dispatch to both channels
    await dispatcher.dispatch(event)
    await sms_observer.notify(sms_event)