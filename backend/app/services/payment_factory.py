"""
Payment factory for payment processor dispatch.

This module provides the factory pattern for creating payment processors.
"""

from abc import ABC, abstractmethod
from typing import Optional

from app.models.finance import Payment


class PaymentProcessor(ABC):
    """
    Abstract base class for payment processors.
    
    Each payment method (M-Pesa, Bank, Cash) should implement this interface.
    """
    
    @abstractmethod
    async def process(self, payment: Payment) -> bool:
        """
        Process a payment.
        
        Returns True if successful, raises exception otherwise.
        """
        pass
    
    @abstractmethod
    async def validate(self, payment: Payment) -> bool:
        """
        Validate payment data.
        
        Returns True if valid, False otherwise.
        """
        pass


class MpesapaymentProcessor(PaymentProcessor):
    """
    M-Pesa payment processor.
    
    Handles payments via M-Pesa Daraja API.
    """
    
    async def process(self, payment: Payment) -> bool:
        """
        Process M-Pesa payment.
        
        In production, this would call the M-Pesa API.
        For now, it's a stub that simulates processing.
        """
        # Validate payment
        if not await self.validate(payment):
            raise ValueError("Invalid M-Pesa payment data")
        
        # In production, call M-Pesa API here
        # For now, just mark as completed
        payment.status = "completed"
        return True
    
    async def validate(self, payment: Payment) -> bool:
        """Validate M-Pesa payment data."""
        # M-Pesa payments should have a reference
        return payment.reference is not None and len(payment.reference) > 0


class BankPaymentProcessor(PaymentProcessor):
    """
    Bank transfer payment processor.
    
    Handles payments via bank transfer.
    """
    
    async def process(self, payment: Payment) -> bool:
        """
        Process bank transfer payment.
        
        In production, this would integrate with bank APIs.
        For now, it's a stub that simulates processing.
        """
        # Validate payment
        if not await self.validate(payment):
            raise ValueError("Invalid bank payment data")
        
        # In production, call bank API here
        payment.status = "completed"
        return True
    
    async def validate(self, payment: Payment) -> bool:
        """Validate bank payment data."""
        # Bank payments should have a reference
        return payment.reference is not None and len(payment.reference) > 0


class CashPaymentProcessor(PaymentProcessor):
    """
    Cash payment processor.
    
    Handles cash payments (manual verification).
    """
    
    async def process(self, payment: Payment) -> bool:
        """
        Process cash payment.
        
        Cash payments are marked as pending until verified.
        """
        # Cash payments are always valid
        payment.status = "pending"
        return True
    
    async def validate(self, payment: Payment) -> bool:
        """Validate cash payment data."""
        # Cash payments don't require additional validation
        return True


class PaymentFactory:
    """
    Factory for creating payment processors.
    
    Uses the factory pattern to dispatch to the correct processor.
    """
    
    @staticmethod
    def create(method: str) -> PaymentProcessor:
        """
        Create a payment processor based on method.
        
        Args:
            method: Payment method (mpesa, bank, cash)
            
        Returns:
            PaymentProcessor instance
            
        Raises:
            ValueError: If method is unknown
        """
        processors = {
            "mpesa": MpesapaymentProcessor,
            "bank": BankPaymentProcessor,
            "cash": CashPaymentProcessor,
        }
        
        if method not in processors:
            raise ValueError(f"Unknown payment method: {method}")
        
        return processors[method]()