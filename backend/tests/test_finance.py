"""
Tests for Finance module - GL accounting, transactions, reconciliation.
"""

import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import (
    GLAccount,
    Transaction,
    Reconciliation,
    TrialBalance,
    CashFlowForecast,
)
from app.schemas.finance import (
    GLAccountCreate,
    GLAccountUpdate,
    TransactionCreate,
    TransactionUpdate,
    ReconciliationCreate,
    CashFlowForecastCreate,
)
from app.services.finance import FinanceService


class TestGLAccounts:
    """GL Account tests."""

    @pytest.mark.asyncio
    async def test_create_gl_account(self, async_session: AsyncSession):
        """Test creating a GL account."""
        service = FinanceService(async_session)
        
        data = GLAccountCreate(
            code="1000",
            name="Cash in Bank",
            account_type="asset",
            description="Main operating bank account",
            is_active=True,
            requires_reconciliation=True,
        )
        
        account = await service.create_gl_account(data)
        
        assert account.id is not None
        assert account.code == "1000"
        assert account.name == "Cash in Bank"
        assert account.account_type == "asset"
        assert account.balance == Decimal("0.00")
        assert account.is_active is True
        await async_session.commit()

    @pytest.mark.asyncio
    async def test_get_gl_account(self, async_session: AsyncSession):
        """Test getting GL account."""
        service = FinanceService(async_session)
        
        data = GLAccountCreate(
            code="2000",
            name="Accounts Payable",
            account_type="liability",
            is_active=True,
        )
        created = await service.create_gl_account(data)
        await async_session.commit()
        
        fetched = await service.get_gl_account(created.id)
        
        assert fetched is not None
        assert fetched.id == created.id
        assert fetched.code == "2000"

    @pytest.mark.asyncio
    async def test_list_gl_accounts(self, async_session: AsyncSession):
        """Test listing GL accounts with filtering."""
        service = FinanceService(async_session)
        
        # Create multiple accounts
        for i, acc_type in enumerate(["asset", "asset", "liability", "revenue"]):
            data = GLAccountCreate(
                code=f"100{i}",
                name=f"Account {i}",
                account_type=acc_type,
                is_active=True if i % 2 == 0 else False,
            )
            await service.create_gl_account(data)
        await async_session.commit()
        
        # List all
        accounts, total = await service.list_gl_accounts()
        assert total >= 4
        
        # Filter by type
        assets, total_assets = await service.list_gl_accounts(account_type="asset")
        assert total_assets == 2
        
        # Filter by active
        active, total_active = await service.list_gl_accounts(is_active=True)
        assert total_active >= 2

    @pytest.mark.asyncio
    async def test_update_gl_account(self, async_session: AsyncSession):
        """Test updating GL account."""
        service = FinanceService(async_session)
        
        data = GLAccountCreate(
            code="3000",
            name="Original Name",
            account_type="equity",
        )
        created = await service.create_gl_account(data)
        await async_session.commit()
        
        update_data = GLAccountUpdate(
            name="Updated Name",
            is_active=False,
        )
        updated = await service.update_gl_account(created.id, update_data)
        await async_session.commit()
        
        assert updated.name == "Updated Name"
        assert updated.is_active is False


class TestTransactions:
    """Transaction tests."""

    @pytest.fixture
    async def gl_account(self, async_session: AsyncSession):
        """Create a GL account for testing."""
        service = FinanceService(async_session)
        data = GLAccountCreate(
            code="1100",
            name="Test Cash Account",
            account_type="asset",
        )
        account = await service.create_gl_account(data)
        await async_session.commit()
        return account

    @pytest.mark.asyncio
    async def test_create_transaction_debit(
        self, async_session: AsyncSession, gl_account: GLAccount
    ):
        """Test creating a debit transaction."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        data = TransactionCreate(
            gl_account_id=gl_account.id,
            date=date.today(),
            amount=Decimal("1000.00"),
            transaction_type="debit",
            description="Cash deposit",
            reference="DEP001",
            source="payment",
        )
        
        transaction = await service.create_transaction(data, user_id)
        await async_session.commit()
        
        assert transaction.id is not None
        assert transaction.amount == Decimal("1000.00")
        assert transaction.transaction_type == "debit"
        assert transaction.created_by == user_id
        
        # Check balance updated
        updated_account = await service.get_gl_account(gl_account.id)
        assert updated_account.balance == Decimal("1000.00")

    @pytest.mark.asyncio
    async def test_create_transaction_credit(
        self, async_session: AsyncSession, gl_account: GLAccount
    ):
        """Test creating a credit transaction."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        # First add balance
        data1 = TransactionCreate(
            gl_account_id=gl_account.id,
            date=date.today(),
            amount=Decimal("1000.00"),
            transaction_type="debit",
            description="Initial deposit",
        )
        await service.create_transaction(data1, user_id)
        await async_session.commit()
        
        # Now withdraw
        data2 = TransactionCreate(
            gl_account_id=gl_account.id,
            date=date.today(),
            amount=Decimal("250.00"),
            transaction_type="credit",
            description="Cash withdrawal",
            reference="WTH001",
        )
        
        transaction = await service.create_transaction(data2, user_id)
        await async_session.commit()
        
        assert transaction.transaction_type == "credit"
        
        # Check balance
        updated_account = await service.get_gl_account(gl_account.id)
        assert updated_account.balance == Decimal("750.00")

    @pytest.mark.asyncio
    async def test_list_transactions(
        self, async_session: AsyncSession, gl_account: GLAccount
    ):
        """Test listing transactions with filtering."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        # Create transactions on different dates
        for i in range(3):
            data = TransactionCreate(
                gl_account_id=gl_account.id,
                date=date.today() - timedelta(days=i),
                amount=Decimal("100.00"),
                transaction_type="debit",
                description=f"Transaction {i}",
            )
            await service.create_transaction(data, user_id)
        await async_session.commit()
        
        # List all
        transactions, total = await service.list_transactions(account_id=gl_account.id)
        assert total == 3
        
        # Filter by date range
        yesterday = date.today() - timedelta(days=1)
        trans_filtered, total_filtered = await service.list_transactions(
            account_id=gl_account.id,
            start_date=yesterday,
        )
        assert total_filtered == 2


class TestReconciliation:
    """Reconciliation tests."""

    @pytest.fixture
    async def reconciliation_account(self, async_session: AsyncSession):
        """Create account with transactions for reconciliation."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        # Create account
        data = GLAccountCreate(
            code="1200",
            name="Bank Account for Reconciliation",
            account_type="asset",
            requires_reconciliation=True,
        )
        account = await service.create_gl_account(data)
        
        # Add transactions
        for i in range(3):
            trans_data = TransactionCreate(
                gl_account_id=account.id,
                date=date.today() - timedelta(days=i),
                amount=Decimal("500.00"),
                transaction_type="debit",
                description=f"Transaction {i}",
            )
            await service.create_transaction(trans_data, user_id)
        
        await async_session.commit()
        return account

    @pytest.mark.asyncio
    async def test_create_reconciliation_balanced(
        self, async_session: AsyncSession, reconciliation_account: GLAccount
    ):
        """Test creating balanced reconciliation."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        # Account balance is 1500 (3 x 500 debits)
        recon_data = ReconciliationCreate(
            gl_account_id=reconciliation_account.id,
            reconciliation_date=date.today(),
            book_balance=Decimal("1500.00"),
            bank_balance=Decimal("1500.00"),
        )
        
        reconciliation = await service.create_reconciliation(recon_data, user_id)
        await async_session.commit()
        
        assert reconciliation.is_balanced is True
        assert reconciliation.difference == Decimal("0.00")

    @pytest.mark.asyncio
    async def test_create_reconciliation_unbalanced(
        self, async_session: AsyncSession, reconciliation_account: GLAccount
    ):
        """Test creating unbalanced reconciliation."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        recon_data = ReconciliationCreate(
            gl_account_id=reconciliation_account.id,
            reconciliation_date=date.today(),
            book_balance=Decimal("1500.00"),
            bank_balance=Decimal("1450.00"),
        )
        
        reconciliation = await service.create_reconciliation(recon_data, user_id)
        await async_session.commit()
        
        assert reconciliation.is_balanced is False
        assert reconciliation.difference == Decimal("50.00")


class TestTrialBalance:
    """Trial balance tests."""

    @pytest.mark.asyncio
    async def test_generate_trial_balance(self, async_session: AsyncSession):
        """Test generating trial balance."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        # Create accounts of different types
        accounts_data = [
            ("1000", "Cash", "asset"),
            ("2000", "AP", "liability"),
            ("3000", "Equity", "equity"),
            ("4000", "Revenue", "revenue"),
            ("5000", "Expense", "expense"),
        ]
        
        for code, name, acc_type in accounts_data:
            data = GLAccountCreate(code=code, name=name, account_type=acc_type)
            await service.create_gl_account(data)
        
        await async_session.commit()
        
        # Generate trial balance
        tb = await service.generate_trial_balance(date.today(), user_id)
        await async_session.commit()
        
        assert tb.as_of_date == date.today()
        assert tb.is_balanced is True
        assert tb.total_debits == Decimal("0.00")
        assert tb.total_credits == Decimal("0.00")


class TestCashFlowForecast:
    """Cash flow forecast tests."""

    @pytest.mark.asyncio
    async def test_create_cash_flow_forecast(self, async_session: AsyncSession):
        """Test creating cash flow forecast."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        forecast = await service.create_cash_flow_forecast(
            month=8,
            year=2026,
            user_id=user_id,
            opening_balance=Decimal("10000.00"),
            projected_inflows=Decimal("5000.00"),
            projected_outflows=Decimal("3000.00"),
            confidence_level="high",
        )
        await async_session.commit()
        
        assert forecast.month == 8
        assert forecast.year == 2026
        assert forecast.opening_balance == Decimal("10000.00")
        assert forecast.projected_closing_balance == Decimal("12000.00")

    @pytest.mark.asyncio
    async def test_list_cash_flow_forecasts(self, async_session: AsyncSession):
        """Test listing cash flow forecasts."""
        service = FinanceService(async_session)
        user_id = uuid4()
        
        # Create forecasts for multiple months
        for month in range(1, 4):
            await service.create_cash_flow_forecast(
                month=month,
                year=2026,
                user_id=user_id,
                opening_balance=Decimal("10000.00"),
                projected_inflows=Decimal("1000.00"),
                projected_outflows=Decimal("500.00"),
            )
        await async_session.commit()
        
        forecasts, total = await service.list_cash_flow_forecasts(year=2026)
        assert total >= 3
