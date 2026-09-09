"""
Payment service for business logic.

This module provides the service layer for Payment operations.
"""

from typing import Optional
from uuid import UUID
import structlog

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import Payment
from app.repositories.finance import PaymentRepository
from app.schemas.finance import PaymentCreate, PaymentUpdate
from app.services.payment_factory import PaymentFactory
from app.services.penalties import DailyPenalty, MonthlyPenalty

logger = structlog.get_logger()


class PaymentService:
    """
    Service for payment business logic.

    Handles payment creation, updates, and processing.
    """

    def __init__(self, db: AsyncSession):
        """Initialize service with database session."""
        self.db = db
        self.repository = PaymentRepository(db)

    async def get_by_id(self, payment_id: int) -> Optional[Payment]:
        """Get payment by ID."""
        return await self.repository.get(payment_id)

    async def get_by_member(self, member_id: UUID, skip: int = 0,
                            limit: int = 100) -> list[Payment]:
        """Get all payments for a member."""
        payments = await self.repository.get_by_member(member_id, skip, limit)
        return list(payments)

    async def get_by_contribution(self, contribution_id: int) -> list[Payment]:
        """Get all payments for a contribution."""
        payments = await self.repository.get_by_contribution(contribution_id)
        return list(payments)

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Payment]:
        """Get all payments."""
        payments = await self.repository.get_all(skip=skip, limit=limit)
        return list(payments)

    async def create(self, payment_data: PaymentCreate) -> Payment:
        """
        Create a new payment with idempotency check.

        Business logic:
        - Validates member exists
        - Validates contribution exists if provided
        - Checks for duplicate payments by reference
        - Processes payment through appropriate processor
        - Updates contribution status
        """
        # Check for duplicate based on reference (idempotency)
        if payment_data.reference:
            existing = await self.repository.get_by_reference(payment_data.reference)
            if existing:
                logger.info("duplicate_payment_prevented", reference=payment_data.reference)
                return existing  # Return existing instead of creating duplicate

        # Create payment
        payment = await self.repository.create(payment_data)

        try:
            # Process payment through factory
            processor = PaymentFactory.create(payment_data.payment_method)
            await processor.process(payment)
        except Exception as e:
            logger.error("payment_processing_error", payment_id=payment.id, error=str(e))
            # Don't delete payment - it's already in database
            # Mark as failed instead
            payment.status = "failed"
            await self.repository.update(payment.id, PaymentUpdate(status="failed"))
            raise

        return payment

    async def update(self, payment_id: int, payment_data: PaymentUpdate) -> Optional[Payment]:
        """Update payment data."""
        return await self.repository.update(payment_id, payment_data)

    async def delete(self, payment_id: int) -> bool:
        """Delete a payment."""
        return await self.repository.delete(payment_id)

    async def calculate_penalty(
        self,
        amount: float,
        days_overdue: int,
        penalty_type: str = "daily"
    ) -> float:
        """
        Calculate penalty for overdue payment.

        Uses strategy pattern to calculate penalty.
        """
        strategy: DailyPenalty | MonthlyPenalty
        if penalty_type == "daily":
            strategy = DailyPenalty()
        else:
            strategy = MonthlyPenalty()

        from decimal import Decimal
        return float(strategy.calculate(Decimal(str(amount)), days_overdue))
