"""
Finance service - Business logic for GL accounting, transactions, reconciliation.
"""

from datetime import datetime, date
from decimal import Decimal
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import apply_optional_estate_scope
from app.models.finance import (
    GLAccount,
    Transaction,
    Reconciliation,
    TrialBalance,
    CashFlowForecast,
)
from app.models.user import User
from app.schemas.finance import (
    GLAccountCreate,
    GLAccountUpdate,
    TransactionCreate,
    TransactionUpdate,
    ReconciliationCreate,
    AccountSummary,
    FinancialSummary,
)


class FinanceService:
    """Service for GL accounting operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== GL ACCOUNTS ====================

    async def create_gl_account(
        self, data: GLAccountCreate, estate_id: Optional[int] = None
    ) -> GLAccount:
        """Create a new GL account."""
        db_account = GLAccount(
            code=data.code,
            name=data.name,
            account_type=data.account_type,
            description=data.description,
            requires_reconciliation=data.requires_reconciliation,
            is_active=data.is_active,
            estate_id=estate_id,
        )
        self.db.add(db_account)
        await self.db.flush()
        await self.db.refresh(db_account)
        return db_account

    async def get_gl_account(self, account_id: int) -> Optional[GLAccount]:
        """Get GL account by ID."""
        stmt = select(GLAccount).where(GLAccount.id == account_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_gl_account_by_code(self, code: str) -> Optional[GLAccount]:
        """Get GL account by code."""
        stmt = select(GLAccount).where(GLAccount.code == code)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_gl_accounts(
        self,
        account_type: Optional[str] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
        estate_id: Optional[int] = None,
        current_user: Optional[User] = None,
    ) -> Tuple[List[GLAccount], int]:
        """List GL accounts with filtering."""
        query = select(GLAccount)
        count_stmt = select(func.count(GLAccount.id))

        if current_user is not None:
            query = apply_optional_estate_scope(query, GLAccount, current_user)
            count_stmt = apply_optional_estate_scope(count_stmt, GLAccount, current_user)
        elif estate_id is not None:
            query = query.where(GLAccount.estate_id == estate_id)
            count_stmt = count_stmt.where(GLAccount.estate_id == estate_id)
        if account_type:
            query = query.where(GLAccount.account_type == account_type)
            count_stmt = count_stmt.where(GLAccount.account_type == account_type)
        if is_active is not None:
            query = query.where(GLAccount.is_active == is_active)
            count_stmt = count_stmt.where(GLAccount.is_active == is_active)

        count_result = await self.db.execute(count_stmt)
        total = int(count_result.scalar() or 0)

        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        accounts = list(result.scalars().all())
        return accounts, total

    async def update_gl_account(
        self, account_id: int, data: GLAccountUpdate
    ) -> Optional[GLAccount]:
        """Update GL account."""
        account = await self.get_gl_account(account_id)
        if not account:
            return None

        if data.name is not None:
            account.name = data.name
        if data.description is not None:
            account.description = data.description
        if data.requires_reconciliation is not None:
            account.requires_reconciliation = data.requires_reconciliation
        if data.is_active is not None:
            account.is_active = data.is_active

        await self.db.flush()
        await self.db.refresh(account)
        return account

    # ==================== TRANSACTIONS ====================

    async def create_transaction(
        self, data: TransactionCreate, user_id: UUID, estate_id: Optional[int] = None
    ) -> Optional[Transaction]:
        """Create a new transaction and update GL account balance."""
        # Verify account exists
        account = await self.get_gl_account(data.gl_account_id)
        if not account:
            raise ValueError(f"GL Account {data.gl_account_id} not found")

        # Create transaction
        db_transaction = Transaction(
            gl_account_id=data.gl_account_id,
            date=data.transaction_date,
            amount=data.amount,
            transaction_type=data.transaction_type,
            description=data.description,
            reference=data.reference,
            source=data.source or "manual",
            created_by=user_id,
            estate_id=estate_id if estate_id is not None else getattr(account, "estate_id", None),
        )
        self.db.add(db_transaction)

        # Update account balance
        if data.transaction_type == "debit":
            account.balance += data.amount
        elif data.transaction_type == "credit":
            account.balance -= data.amount
        else:
            raise ValueError(f"Invalid transaction type: {data.transaction_type}")

        await self.db.flush()
        await self.db.refresh(db_transaction)
        return db_transaction

    async def get_transaction(self, transaction_id: int) -> Optional[Transaction]:
        """Get transaction by ID."""
        stmt = (
            select(Transaction)
            .where(Transaction.id == transaction_id)
            .options(selectinload(Transaction.gl_account))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_transactions(
        self,
        account_id: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        is_reconciled: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
        estate_id: Optional[int] = None,
        current_user: Optional[User] = None,
    ) -> Tuple[List[Transaction], int]:
        """List transactions with filtering."""
        query = select(Transaction)
        count_stmt = select(func.count(Transaction.id))

        if current_user is not None:
            query = apply_optional_estate_scope(query, Transaction, current_user)
            count_stmt = apply_optional_estate_scope(count_stmt, Transaction, current_user)
        elif estate_id is not None:
            query = query.where(Transaction.estate_id == estate_id)
            count_stmt = count_stmt.where(Transaction.estate_id == estate_id)
        if account_id:
            query = query.where(Transaction.gl_account_id == account_id)
            count_stmt = count_stmt.where(Transaction.gl_account_id == account_id)
        if start_date:
            query = query.where(Transaction.date >= start_date)
            count_stmt = count_stmt.where(Transaction.date >= start_date)
        if end_date:
            query = query.where(Transaction.date <= end_date)
            count_stmt = count_stmt.where(Transaction.date <= end_date)
        if is_reconciled is not None:
            query = query.where(Transaction.is_reconciled == is_reconciled)
            count_stmt = count_stmt.where(Transaction.is_reconciled == is_reconciled)

        count_result = await self.db.execute(count_stmt)
        total = int(count_result.scalar() or 0)

        query = query.order_by(Transaction.date.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        transactions = list(result.scalars().all())
        return transactions, total

    async def update_transaction(
        self, transaction_id: int, data: TransactionUpdate
    ) -> Optional[Transaction]:
        """Update transaction (limited fields to prevent balance issues)."""
        transaction = await self.get_transaction(transaction_id)
        if not transaction:
            return None

        if data.description is not None:
            transaction.description = data.description
        if data.reference is not None:
            transaction.reference = data.reference
        if data.is_reconciled is not None:
            transaction.is_reconciled = data.is_reconciled
            if data.is_reconciled:
                transaction.reconciled_at = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(transaction)
        return transaction

    # ==================== RECONCILIATION ====================

    async def create_reconciliation(
        self,
        data: ReconciliationCreate,
        user_id: UUID,
        estate_id: Optional[int] = None,
    ) -> Reconciliation:
        """Create account reconciliation record."""
        difference = data.book_balance - data.bank_balance
        is_balanced = difference == Decimal("0.00")

        db_recon = Reconciliation(
            gl_account_id=data.gl_account_id,
            reconciliation_date=data.reconciliation_date,
            book_balance=data.book_balance,
            bank_balance=data.bank_balance,
            difference=difference,
            is_balanced=is_balanced,
            reconciled_by=user_id,
            notes=data.notes,
            estate_id=estate_id,
        )
        self.db.add(db_recon)

        # Mark related transactions as reconciled
        if is_balanced:
            stmt = (
                update(Transaction)
                .where(
                    and_(
                        Transaction.gl_account_id == data.gl_account_id,
                        Transaction.date <= data.reconciliation_date,
                        Transaction.is_reconciled.is_(False),
                    )
                )
                .values(is_reconciled=True, reconciled_at=datetime.utcnow())
            )
            await self.db.execute(stmt)

        await self.db.flush()
        await self.db.refresh(db_recon)
        return db_recon

    async def get_reconciliation(self, recon_id: int) -> Optional[Reconciliation]:
        """Get reconciliation record by ID."""
        stmt = select(Reconciliation).where(Reconciliation.id == recon_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_reconciliations(
        self,
        account_id: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        is_balanced: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
        estate_id: Optional[int] = None,
        current_user: Optional[User] = None,
    ) -> Tuple[List[Reconciliation], int]:
        """List reconciliation records."""
        query = select(Reconciliation)
        count_stmt = select(func.count(Reconciliation.id))

        if current_user is not None:
            query = apply_optional_estate_scope(query, Reconciliation, current_user)
            count_stmt = apply_optional_estate_scope(count_stmt, Reconciliation, current_user)
        elif estate_id is not None:
            query = query.where(Reconciliation.estate_id == estate_id)
            count_stmt = count_stmt.where(Reconciliation.estate_id == estate_id)
        if account_id:
            query = query.where(Reconciliation.gl_account_id == account_id)
            count_stmt = count_stmt.where(Reconciliation.gl_account_id == account_id)
        if start_date:
            query = query.where(Reconciliation.reconciliation_date >= start_date)
            count_stmt = count_stmt.where(Reconciliation.reconciliation_date >= start_date)
        if end_date:
            query = query.where(Reconciliation.reconciliation_date <= end_date)
            count_stmt = count_stmt.where(Reconciliation.reconciliation_date <= end_date)
        if is_balanced is not None:
            query = query.where(Reconciliation.is_balanced == is_balanced)
            count_stmt = count_stmt.where(Reconciliation.is_balanced == is_balanced)

        count_result = await self.db.execute(count_stmt)
        total = int(count_result.scalar() or 0)

        query = query.order_by(Reconciliation.reconciliation_date.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        records = list(result.scalars().all())
        return records, total

    # ==================== TRIAL BALANCE ====================

    async def generate_trial_balance(
        self, as_of_date: date, user_id: UUID
    ) -> TrialBalance:
        """Generate trial balance for a specific date."""
        # Get all GL accounts
        stmt = select(GLAccount).where(GLAccount.is_active)
        result = await self.db.execute(stmt)
        accounts = result.scalars().all()

        total_debits = Decimal("0.00")
        total_credits = Decimal("0.00")

        for account in accounts:
            # Classify debits/credits by account type
            if account.account_type in ["asset", "expense"]:
                if account.balance >= 0:
                    total_debits += account.balance
                else:
                    total_credits += abs(account.balance)
            elif account.account_type in ["liability", "equity", "revenue"]:
                if account.balance >= 0:
                    total_credits += account.balance
                else:
                    total_debits += abs(account.balance)

        is_balanced = total_debits == total_credits

        db_tb = TrialBalance(
            as_of_date=as_of_date,
            total_debits=total_debits,
            total_credits=total_credits,
            is_balanced=is_balanced,
            generated_by=user_id,
        )
        self.db.add(db_tb)
        await self.db.flush()
        await self.db.refresh(db_tb)
        return db_tb

    async def get_trial_balance(self, as_of_date: date) -> Optional[TrialBalance]:
        """Get trial balance for a date."""
        stmt = select(TrialBalance).where(TrialBalance.as_of_date == as_of_date)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    # ==================== CASH FLOW FORECAST ====================

    async def create_cash_flow_forecast(
        self, month: int, year: int, user_id: UUID, **kwargs
    ) -> CashFlowForecast:
        """Create cash flow forecast."""
        opening_balance = kwargs.get("opening_balance", Decimal("0.00"))
        projected_inflows = kwargs.get("projected_inflows", Decimal("0.00"))
        projected_outflows = kwargs.get("projected_outflows", Decimal("0.00"))

        projected_closing = opening_balance + projected_inflows - projected_outflows

        db_forecast = CashFlowForecast(
            forecast_date=date(year, month, 1),
            month=month,
            year=year,
            opening_balance=opening_balance,
            projected_inflows=projected_inflows,
            projected_outflows=projected_outflows,
            projected_closing_balance=projected_closing,
            confidence_level=kwargs.get("confidence_level", "medium"),
            notes=kwargs.get("notes"),
            created_by=user_id,
        )
        self.db.add(db_forecast)
        await self.db.flush()
        await self.db.refresh(db_forecast)
        return db_forecast

    async def list_cash_flow_forecasts(
        self,
        year: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[CashFlowForecast], int]:
        """List cash flow forecasts."""
        query = select(CashFlowForecast)

        if year:
            query = query.where(CashFlowForecast.year == year)

        count_stmt = select(func.count(CashFlowForecast.id))
        if year:
            count_stmt = count_stmt.where(CashFlowForecast.year == year)

        count_result = await self.db.execute(count_stmt)
        total = int(count_result.scalar() or 0)

        query = query.order_by(CashFlowForecast.forecast_date.asc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        forecasts = list(result.scalars().all())
        return forecasts, total

    # ==================== FINANCIAL REPORTS ====================

    async def get_account_summary(
        self, account_id: int, start_date: date, end_date: date
    ) -> Optional[AccountSummary]:
        """Get account activity summary."""
        account = await self.get_gl_account(account_id)
        if not account:
            return None

        # Get transactions
        stmt = select(Transaction).where(
            and_(
                Transaction.gl_account_id == account_id,
                Transaction.date >= start_date,
                Transaction.date <= end_date,
            )
        )
        result = await self.db.execute(stmt)
        transactions = result.scalars().all()

        total_debits = sum(
            (t.amount for t in transactions if t.transaction_type == "debit"),
            Decimal("0.00"),
        )
        total_credits = sum(
            (t.amount for t in transactions if t.transaction_type == "credit"),
            Decimal("0.00"),
        )

        # Calculate opening balance
        opening_balance = account.balance - (total_debits - total_credits)

        return AccountSummary(
            account_id=account.id,
            account_code=account.code,
            account_name=account.name,
            account_type=account.account_type,
            opening_balance=opening_balance,
            total_debits=total_debits,
            total_credits=total_credits,
            closing_balance=account.balance,
            transaction_count=len(transactions),
        )

    async def get_financial_summary(
        self,
        as_of_date: date,
        estate_id: Optional[int] = None,
        current_user: Optional[User] = None,
    ) -> Optional[FinancialSummary]:
        """Get overall financial summary."""
        # Get all active accounts
        stmt = select(GLAccount).where(GLAccount.is_active)
        if current_user is not None:
            stmt = apply_optional_estate_scope(stmt, GLAccount, current_user)
        elif estate_id is not None:
            stmt = stmt.where(GLAccount.estate_id == estate_id)
        result = await self.db.execute(stmt)
        accounts = result.scalars().all()

        if not accounts:
            return None

        accounts_summary = []
        assets = Decimal("0.00")
        liabilities = Decimal("0.00")
        equity = Decimal("0.00")
        revenue = Decimal("0.00")
        expenses = Decimal("0.00")

        for account in accounts:
            summary = await self.get_account_summary(
                account.id, date(as_of_date.year, 1, 1), as_of_date
            )
            if summary:
                accounts_summary.append(summary)

                if account.account_type == "asset":
                    assets += account.balance
                elif account.account_type == "liability":
                    liabilities += account.balance
                elif account.account_type == "equity":
                    equity += account.balance
                elif account.account_type == "revenue":
                    revenue += account.balance
                elif account.account_type == "expense":
                    expenses += account.balance

        net_income = revenue - expenses

        return FinancialSummary(
            as_of_date=as_of_date,
            assets_total=assets,
            liabilities_total=liabilities,
            equity_total=equity,
            revenue_total=revenue,
            expense_total=expenses,
            net_income=net_income,
            accounts=accounts_summary,
        )

    async def delete_gl_account(self, account_id: int) -> bool:
        """Delete a GL account."""
        account = await self.get_gl_account(account_id)
        if not account:
            return False

        # Check if account has transactions
        stmt = select(func.count(Transaction.id)).where(Transaction.gl_account_id == account_id)
        result = await self.db.execute(stmt)
        if (result.scalar() or 0) > 0:
            raise ValueError("Cannot delete account with transactions. Deactivate it instead.")

        await self.db.delete(account)
        return True

    async def delete_transaction(self, transaction_id: int) -> bool:
        """Delete a transaction and update account balance."""
        stmt = select(Transaction).where(Transaction.id == transaction_id)
        result = await self.db.execute(stmt)
        transaction = result.scalar_one_or_none()

        if not transaction:
            return False

        # Reverse balance impact before deleting
        account = await self.get_gl_account(transaction.gl_account_id)
        if account:
            if transaction.transaction_type == "debit":
                account.balance -= transaction.amount
            else:
                account.balance += transaction.amount
            self.db.add(account)

        await self.db.delete(transaction)
        return True
