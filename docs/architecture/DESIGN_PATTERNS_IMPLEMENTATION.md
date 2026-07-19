---
version: "1.0.0"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/architecture/PHASE_1_ARCHITECTURE.md"
  - "backend/app/repositories/base.py"
  - "backend/app/services/"
---

# Design Patterns Implementation Guide

This document provides detailed implementation guidance for the design patterns used in Estate Manager.

---

## Table of Contents

1. [Repository Pattern](#repository-pattern)
2. [Service Layer Pattern](#service-layer-pattern)
3. [Factory Pattern](#factory-pattern)
4. [Strategy Pattern](#strategy-pattern)
5. [Observer Pattern](#observer-pattern)
6. [Usage Examples](#usage-examples)
7. [Testing Patterns](#testing-patterns)

---

## Repository Pattern

### Purpose

The Repository pattern abstracts data access logic, providing a clean interface between the business logic layer and the data access layer. This enables:
- Testability through easy mocking
- Separation of concerns
- Consistent data access patterns
- Type safety through generics

### Implementation

```python
# File: backend/app/repositories/base.py

from abc import ABC, abstractmethod
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base

ModelType = TypeVar("ModelType", bound=Base)

class BaseRepository(ABC):
    """Abstract base repository providing common CRUD operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    @abstractmethod
    async def get(self, id: Any) -> Optional[ModelType]:
        pass
    
    @abstractmethod
    async def get_all(self, skip: int = 0, limit: int = 100, filters: Optional[Dict[str, Any]] = None) -> List[ModelType]:
        pass
    
    @abstractmethod
    async def create(self, data: CreateSchemaType) -> ModelType:
        pass
    
    @abstractmethod
    async def update(self, id: Any, data: UpdateSchemaType) -> Optional[ModelType]:
        pass
    
    @abstractmethod
    async def delete(self, id: Any) -> bool:
        pass

class SQLAlchemyRepository(BaseRepository, Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """Generic SQLAlchemy implementation of BaseRepository."""
    
    def __init__(self, db: AsyncSession, model: Type[ModelType]):
        super().__init__(db)
        self.model = model
    
    async def get(self, id: Any) -> Optional[ModelType]:
        result = await self.db.execute(select(self.model).where(self.model.id == id))
        return result.scalar_one_or_none()
    
    async def create(self, data: CreateSchemaType) -> ModelType:
        obj = self.model(**data.model_dump())
        self.db.add(obj)
        await self.db.commit()
        await self.db.refresh(obj)
        return obj
```

### Concrete Implementation

```python
# File: backend/app/repositories/member.py

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.schemas.member import MemberCreate, MemberUpdate
from app.repositories.base import SQLAlchemyRepository

class MemberRepository(SQLAlchemyRepository[Member, MemberCreate, MemberUpdate]):
    """Concrete repository for Member model."""
    
    def __init__(self, db: AsyncSession):
        super().__init__(db, Member)
    
    async def get_by_user_id(self, user_id: str) -> Optional[Member]:
        result = await self.db.execute(
            select(self.model).where(self.model.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_member_number(self, member_number: str) -> Optional[Member]:
        result = await self.db.execute(
            select(self.model).where(self.model.member_number == member_number)
        )
        return result.scalar_one_or_none()
    
    async def calculate_balance(self, member_id: str) -> float:
        # Complex query to calculate member balance
        ...
```

---

## Service Layer Pattern

### Purpose

The Service Layer pattern encapsulates business logic, keeping endpoint handlers thin and focused on:
- Request/response handling
- HTTP-specific concerns
- Delegation to services for business logic

### Implementation

```python
# File: backend/app/services/member.py

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.models.user import User
from app.repositories.member import MemberRepository
from app.schemas.member import MemberCreate, MemberUpdate

class MemberService:
    """Service for member business logic."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = MemberRepository(db)
    
    async def get_by_id(self, member_id: UUID) -> Optional[Member]:
        return await self.repository.get(member_id)
    
    async def create(self, member_data: MemberCreate, user: User) -> Member:
        # Business logic validation
        existing = await self.repository.get_by_user_id(member_data.id)
        if existing:
            raise ValueError("Member already exists for this user")
        
        existing_number = await self.repository.get_by_member_number(member_data.member_number)
        if existing_number:
            raise ValueError("Member number already in use")
        
        return await self.repository.create(member_data)
    
    async def calculate_balance(self, member_id: UUID) -> float:
        """Complex business logic for balance calculation."""
        return await self.repository.calculate_balance(member_id)
```

### Usage in Endpoints

```python
# File: backend/app/api/v1/endpoints/members.py

from fastapi import Depends, APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.member import MemberService
from app.core.deps import get_current_user, require_permissions

router = APIRouter()

@router.get("/")
async def get_members(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_permissions("member:read")),
):
    service = MemberService(db)
    return await service.get_all(skip=skip, limit=limit)
```

---

## Factory Pattern

### Purpose

The Factory pattern provides a centralized way to create objects based on type parameters, enabling:
- Easy extension for new payment methods
- Centralized object creation logic
- Runtime type determination

### Implementation

```python
# File: backend/app/services/payment_factory.py

from abc import ABC, abstractmethod
from typing import Optional

from app.models.finance import Payment

class PaymentProcessor(ABC):
    """Abstract base class for payment processors."""
    
    @abstractmethod
    async def process(self, payment: Payment) -> bool:
        pass
    
    @abstractmethod
    async def validate(self, payment: Payment) -> bool:
        pass

class MpesaPaymentProcessor(PaymentProcessor):
    """M-Pesa payment processor."""
    
    async def process(self, payment: Payment) -> bool:
        if not await self.validate(payment):
            raise ValueError("Invalid M-Pesa payment data")
        # Call M-Pesa API
        payment.status = "completed"
        return True
    
    async def validate(self, payment: Payment) -> bool:
        return payment.reference is not None and len(payment.reference) > 0

class BankPaymentProcessor(PaymentProcessor):
    """Bank transfer payment processor."""
    
    async def process(self, payment: Payment) -> bool:
        if not await self.validate(payment):
            raise ValueError("Invalid bank payment data")
        payment.status = "completed"
        return True

class CashPaymentProcessor(PaymentProcessor):
    """Cash payment processor."""
    
    async def process(self, payment: Payment) -> bool:
        payment.status = "pending"
        return True
    
    async def validate(self, payment: Payment) -> bool:
        return True

class PaymentFactory:
    """Factory for creating payment processors."""
    
    @staticmethod
    def create(method: str) -> PaymentProcessor:
        processors = {
            "mpesa": MpesaPaymentProcessor,
            "bank": BankPaymentProcessor,
            "cash": CashPaymentProcessor,
        }
        
        if method not in processors:
            raise ValueError(f"Unknown payment method: {method}")
        
        return processors[method]()

# Usage
processor = PaymentFactory.create("mpesa")
await processor.process(payment)
```

---

## Strategy Pattern

### Purpose

The Strategy pattern enables selecting algorithms at runtime, making it easy to:
- Switch between penalty calculation methods
- Add new strategies without modifying existing code
- Test strategies independently

### Implementation

```python
# File: backend/app/services/penalties.py

from abc import ABC, abstractmethod
from decimal import Decimal

class PenaltyStrategy(ABC):
    """Abstract base class for penalty calculation strategies."""
    
    @abstractmethod
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        pass

class DailyPenalty(PenaltyStrategy):
    """Daily penalty strategy - 0.1% per day."""
    
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        return amount * Decimal("0.001") * days_overdue

class MonthlyPenalty(PenaltyStrategy):
    """Monthly penalty strategy - 5% flat per month."""
    
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        return amount * Decimal("0.05")

class NoPenalty(PenaltyStrategy):
    """No penalty strategy - returns zero."""
    
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        return Decimal("0")

# Usage
strategy = DailyPenalty()  # or MonthlyPenalty(), NoPenalty()
penalty = strategy.calculate(amount_due, days_overdue)
```

---

## Observer Pattern

### Purpose

The Observer pattern enables event-driven notifications, allowing:
- Decoupled notification handling
- Multiple notification channels
- Easy extension for new notification types

### Implementation

```python
# File: backend/app/services/notifications.py

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

import structlog

logger = structlog.get_logger()

@dataclass
class Event:
    """Base event class for notifications."""
    event_type: str
    data: dict
    recipient: Optional[str] = None

class NotificationObserver(ABC):
    """Abstract base class for notification observers."""
    
    @abstractmethod
    async def notify(self, event: Event) -> bool:
        pass

class EmailNotification(NotificationObserver):
    """Email notification observer."""
    
    async def notify(self, event: Event) -> bool:
        # Send email via SMTP
        logger.info("email_notification_sent", ...)
        return True

class SMSNotification(NotificationObserver):
    """SMS notification observer."""
    
    async def notify(self, event: Event) -> bool:
        # Send SMS via Twilio
        logger.info("sms_notification_sent", ...)
        return True

class PushNotification(NotificationObserver):
    """Push notification observer."""
    
    async def notify(self, event: Event) -> bool:
        # Send push via Firebase
        logger.info("push_notification_sent", ...)
        return True

class WhatsAppNotification(NotificationObserver):
    """WhatsApp notification observer."""
    
    async def notify(self, event: Event) -> bool:
        # Send WhatsApp via Business API
        logger.info("whatsapp_notification_sent", ...)
        return True

class NotificationDispatcher:
    """Dispatcher for sending notifications to all observers."""
    
    def __init__(self):
        self._observers: list[NotificationObserver] = []
    
    def add_observer(self, observer: NotificationObserver) -> None:
        self._observers.append(observer)
    
    async def dispatch(self, event: Event) -> list[bool]:
        results = []
        for observer in self._observers:
            try:
                result = await observer.notify(event)
                results.append(result)
            except Exception:
                results.append(False)
        return results

# Global dispatcher instance
dispatcher = NotificationDispatcher()

# Usage
event = Event(
    event_type="payment_recorded",
    data={"payment_id": 123, "amount": "1000"},
    recipient="user@example.com"
)
await dispatcher.dispatch(event)
```

---

## Usage Examples

### Creating a Service with All Patterns

```python
# Example: Payment Service using all patterns

from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.payment_factory import PaymentFactory
from app.services.penalties import DailyPenalty
from app.services.notifications import Event, dispatcher
from app.repositories.finance import FinanceRepository

class PaymentService:
    """Payment service demonstrating all design patterns."""
    
    def __init__(self, db: AsyncSession):
        self.repository = FinanceRepository(db)
    
    async def process_payment(self, payment_data: dict) -> Payment:
        # Factory Pattern
        processor = PaymentFactory.create(payment_data["method"])
        payment = await self.repository.create(PaymentCreate(**payment_data))
        
        # Strategy Pattern for penalty
        penalty_strategy = DailyPenalty()
        days_overdue = self._calculate_days_overdue(payment)
        penalty = penalty_strategy.calculate(
            Decimal(str(payment.amount)), 
            days_overdue
        )
        
        # Observer Pattern for notifications
        event = Event(
            event_type="payment_processed",
            data={"payment_id": payment.id, "penalty": str(penalty)},
            recipient=payment_data.get("email")
        )
        await dispatcher.dispatch(event)
        
        return payment
```

---

## Testing Patterns

### Testing Repository Pattern

```python
# File: backend/tests/test_repository.py

import pytest
from unittest.mock import AsyncMock, MagicMock

@pytest.mark.asyncio
async def test_member_repository_create():
    db = AsyncMock()
    repository = MemberRepository(db)
    
    member_data = MemberCreate(
        id="user-123",
        member_number="MEM001",
        first_name="John",
        last_name="Doe"
    )
    
    result = await repository.create(member_data)
    assert result is not None
    db.add.assert_called_once()
    db.commit.assert_called_once()
```

### Testing Service Layer

```python
@pytest.mark.asyncio
async def test_member_service_create():
    db = AsyncMock()
    service = MemberService(db)
    
    member_data = MemberCreate(
        id="user-123",
        member_number="MEM001",
        first_name="John",
        last_name="Doe"
    )
    
    # Mock repository responses
    service.repository.get_by_user_id = AsyncMock(return_value=None)
    service.repository.get_by_member_number = AsyncMock(return_value=None)
    service.repository.create = AsyncMock(return_value=MagicMock())
    
    result = await service.create(member_data)
    assert result is not None
```

---

## Definition of Done

- [x] All design patterns implemented
- [x] Patterns documented with code examples
- [x] Patterns integrated into services
- [x] Tests for pattern implementations
- [x] Usage guide created