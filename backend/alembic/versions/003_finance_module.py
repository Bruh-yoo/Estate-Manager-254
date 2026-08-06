"""
Phase 2 Week 5A - Finance Module Database Schema

Migration ID: 003_finance_module
Created: 2026-07-20
Description: Add GL accounting tables - GLAccounts, Transactions, Reconciliations, Trial Balance, Cash Flow Forecast

Tables:
  - gl_accounts: General ledger accounts (master data)
  - transactions: Individual debit/credit entries
  - reconciliations: Account reconciliation records
  - trial_balances: Point-in-time financial snapshots
  - cash_flow_forecasts: Projected cash positions
"""

# revision identifiers, used by Alembic.
revision = "003_finance_module"
down_revision = "002_seed_data"
branch_labels = None
depends_on = None

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


def upgrade() -> None:
    # GL Accounts table
    op.create_table(
        "gl_accounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("account_type", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("balance", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("requires_reconciliation", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("idx_gl_account_code", "gl_accounts", ["code"])
    op.create_index("idx_gl_account_type_active", "gl_accounts", ["account_type", "is_active"])
    op.create_index("ix_gl_accounts_is_active", "gl_accounts", ["is_active"])
    op.create_index("ix_gl_accounts_name", "gl_accounts", ["name"])

    # Transactions table
    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("gl_account_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("transaction_type", sa.String(length=20), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("reference", sa.String(length=100), nullable=True),
        sa.Column("source", sa.String(length=100), nullable=True),
        sa.Column("is_reconciled", sa.Boolean(), nullable=False),
        sa.Column("reconciled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["gl_account_id"], ["gl_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_transaction_account_date", "transactions", ["gl_account_id", "date"])
    op.create_index("idx_transaction_date_reconciled", "transactions", ["date", "is_reconciled"])
    op.create_index("idx_transaction_reference", "transactions", ["reference"])
    op.create_index("ix_transactions_created_by", "transactions", ["created_by"])
    op.create_index("ix_transactions_created_at", "transactions", ["created_at"])
    op.create_index("ix_transactions_gl_account_id", "transactions", ["gl_account_id"])
    op.create_index("ix_transactions_is_reconciled", "transactions", ["is_reconciled"])

    # Reconciliations table
    op.create_table(
        "reconciliations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("gl_account_id", sa.Integer(), nullable=False),
        sa.Column("reconciliation_date", sa.Date(), nullable=False),
        sa.Column("book_balance", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("bank_balance", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("difference", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("is_balanced", sa.Boolean(), nullable=False),
        sa.Column("reconciled_by", sa.UUID(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["gl_account_id"], ["gl_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reconciled_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_reconciliation_account_date", "reconciliations", ["gl_account_id", "reconciliation_date"])
    op.create_index("ix_reconciliations_is_balanced", "reconciliations", ["is_balanced"])

    # Trial Balances table
    op.create_table(
        "trial_balances",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column("total_debits", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("total_credits", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("is_balanced", sa.Boolean(), nullable=False),
        sa.Column("generated_by", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["generated_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("as_of_date"),
    )
    op.create_index("ix_trial_balances_as_of_date", "trial_balances", ["as_of_date"])
    op.create_index("ix_trial_balances_is_balanced", "trial_balances", ["is_balanced"])

    # Cash Flow Forecasts table
    op.create_table(
        "cash_flow_forecasts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("forecast_date", sa.Date(), nullable=False),
        sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("opening_balance", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("projected_inflows", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("projected_outflows", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("projected_closing_balance", sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column("confidence_level", sa.String(length=20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_cashflow_forecast_month_year", "cash_flow_forecasts", ["month", "year"])
    op.create_index("idx_cashflow_forecast_date", "cash_flow_forecasts", ["forecast_date"])
    op.create_index("ix_cash_flow_forecasts_created_at", "cash_flow_forecasts", ["created_at"])


def downgrade() -> None:
    op.drop_table("cash_flow_forecasts")
    op.drop_table("trial_balances")
    op.drop_table("reconciliations")
    op.drop_table("transactions")
    op.drop_table("gl_accounts")
