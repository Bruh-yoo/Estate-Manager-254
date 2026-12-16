"""Repository and service layer tests."""

import pytest

from app.repositories.finance import PaymentRepository
from app.repositories.member import MemberRepository
from app.repositories.property import PlotRepository
from app.schemas.finance import PaymentCreate
from app.schemas.member import MemberCreate
from app.schemas.property import PlotCreate
from app.services.member import MemberService


@pytest.mark.asyncio
async def test_member_repository_get_all(db):
    """Test member repository get_all method."""
    repo = MemberRepository(db)
    members = await repo.get_all()
    assert isinstance(members, list)


@pytest.mark.asyncio
async def test_member_repository_create_and_get(db):
    """Test member repository create and get methods."""
    repo = MemberRepository(db)

    # Create a test user first
    from app.core.security import get_password_hash
    from app.models.user import User

    user = User(
        email="member_test@example.com",
        password_hash=get_password_hash("Password123"),
        first_name="Test",
        last_name="Member",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Create member
    member_data = MemberCreate(
        id=user.id,
        member_number="M001",
        status="active",
    )

    member = await repo.create(member_data)
    assert member.id == user.id
    assert member.member_number == "M001"

    # Get member
    fetched = await repo.get(user.id)
    assert fetched is not None
    assert fetched.member_number == "M001"


@pytest.mark.asyncio
async def test_plot_repository_create_and_get(db):
    """Test plot repository create and get methods."""
    repo = PlotRepository(db)

    plot_data = PlotCreate(
        plot_number="P001",
        category="residential",
    )

    plot = await repo.create(plot_data)
    assert plot.plot_number == "P001"

    # Get plot
    fetched = await repo.get(plot.id)
    assert fetched is not None
    assert fetched.plot_number == "P001"


@pytest.mark.asyncio
async def test_payment_repository_create_and_get(db):
    """Test payment repository create and get methods."""
    repo = PaymentRepository(db)

    # Create a test user and member first
    from app.core.security import get_password_hash
    from app.models.member import Member
    from app.models.user import User

    user = User(
        email="payment_test@example.com",
        password_hash=get_password_hash("Password123"),
        first_name="Payment",
        last_name="Test",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    member = Member(
        id=user.id,
        member_number="PM001",
    )
    db.add(member)
    await db.commit()
    await db.refresh(member)

    # Create payment
    payment_data = PaymentCreate(
        member_id=member.id,
        amount=1000.00,
        payment_date="2024-01-01",
        payment_method="cash",
    )

    payment = await repo.create(payment_data)
    assert payment.amount == 1000.00
    assert payment.payment_method == "cash"


@pytest.mark.asyncio
async def test_member_service_calculate_balance(db):
    """Test member service calculate_balance method."""
    service = MemberService(db)

    # Create a test user and member
    from app.core.security import get_password_hash
    from app.models.member import Member
    from app.models.user import User

    user = User(
        email="balance_test@example.com",
        password_hash=get_password_hash("Password123"),
        first_name="Balance",
        last_name="Test",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    member = Member(
        id=user.id,
        member_number="BAL001",
    )
    db.add(member)
    await db.commit()
    await db.refresh(member)

    # Calculate balance (should be 0 for new member)
    balance = await service.calculate_balance(member.id)
    assert balance == 0.0


@pytest.mark.asyncio
async def test_payment_factory_dispatch(db):
    """Test payment factory creates correct processor."""
    from app.services.payment_factory import (
        BankPaymentProcessor,
        CashPaymentProcessor,
        MpesapaymentProcessor,
        PaymentFactory,
    )

    # Test M-Pesa processor
    mpesa_processor = PaymentFactory.create("mpesa")
    assert isinstance(mpesa_processor, MpesapaymentProcessor)

    # Test Bank processor
    bank_processor = PaymentFactory.create("bank")
    assert isinstance(bank_processor, BankPaymentProcessor)

    # Test Cash processor
    cash_processor = PaymentFactory.create("cash")
    assert isinstance(cash_processor, CashPaymentProcessor)

    # Test invalid method
    with pytest.raises(ValueError, match="Unknown payment method"):
        PaymentFactory.create("invalid")


@pytest.mark.asyncio
async def test_penalty_strategies():
    """Test penalty strategy calculations."""
    from decimal import Decimal

    from app.services.penalties import DailyPenalty, MonthlyPenalty, NoPenalty

    amount = Decimal("1000.00")

    # Test daily penalty
    daily = DailyPenalty()
    daily_penalty = daily.calculate(amount, 10)
    assert daily_penalty == Decimal("10.00")  # 1000 * 0.001 * 10

    # Test monthly penalty
    monthly = MonthlyPenalty()
    monthly_penalty = monthly.calculate(amount, 0)
    assert monthly_penalty == Decimal("50.00")  # 1000 * 0.05

    # Test no penalty
    no_penalty = NoPenalty()
    result = no_penalty.calculate(amount, 100)
    assert result == Decimal("0.00")


@pytest.mark.asyncio
async def test_notification_observers():
    """Test notification observer pattern."""
    from unittest.mock import AsyncMock, patch

    from app.services.notifications import (
        EmailNotification,
        Event,
        PushNotification,
        SMSNotification,
        WhatsAppNotification,
    )

    # Create test event
    event = Event(
        event_type="test_event",
        data={"message": "Test notification"},
        recipient="test@example.com"
    )

    # Test Email notification (mock SMTP-backed send so no server is required)
    email_observer = EmailNotification()
    email_observer.email_service.send_email = AsyncMock(return_value=True)
    result = await email_observer.notify(event)
    assert result is True

    # Test SMS notification (mock the Twilio client)
    with patch("twilio.rest.Client"):
        sms_observer = SMSNotification(twilio_sid="AC_test_sid", twilio_token="test_token")
        sms_observer.from_number = "+15550000000"
        result = await sms_observer.notify(event)
        assert result is True

    # Test Push notification
    push_observer = PushNotification()
    result = await push_observer.notify(event)
    assert result is True

    # Test WhatsApp notification
    whatsapp_observer = WhatsAppNotification()
    result = await whatsapp_observer.notify(event)
    assert result is True


@pytest.mark.asyncio
async def test_notification_dispatcher():
    """Test notification dispatcher."""
    from unittest.mock import AsyncMock, patch

    from app.services.notifications import (
        EmailNotification,
        Event,
        NotificationDispatcher,
        SMSNotification,
    )

    dispatcher = NotificationDispatcher()

    # Create test event
    event = Event(
        event_type="test_event",
        data={"message": "Test notification"},
        recipient="test@example.com"
    )

    # Add observers to dispatcher
    email_observer = EmailNotification()
    email_observer.email_service.send_email = AsyncMock(return_value=True)
    sms_observer = SMSNotification(twilio_sid="AC_test_sid", twilio_token="test_token")
    sms_observer.from_number = "+15550000000"

    dispatcher.add_observer(email_observer)
    dispatcher.add_observer(sms_observer)

    # Dispatch event (mock external I/O so no SMTP/Twilio server is required)
    with patch("twilio.rest.Client"):
        results = await dispatcher.dispatch(event)
    assert len(results) == 2
    assert all(results)


@pytest.mark.asyncio
async def test_notification_observer_no_recipient():
    """Test notification observer with no recipient."""
    from app.services.notifications import (
        EmailNotification,
        Event,
        PushNotification,
        SMSNotification,
        WhatsAppNotification,
    )

    # Create event without recipient
    event = Event(
        event_type="test_event",
        data={"message": "Test notification"},
        recipient=None
    )

    # All observers should return False when no recipient
    email_observer = EmailNotification()
    assert await email_observer.notify(event) is False

    sms_observer = SMSNotification()
    assert await sms_observer.notify(event) is False

    push_observer = PushNotification()
    assert await push_observer.notify(event) is False

    whatsapp_observer = WhatsAppNotification()
    assert await whatsapp_observer.notify(event) is False
