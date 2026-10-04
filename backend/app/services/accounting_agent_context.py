"""
Build accounting snapshots from live GL data for the Accounting Agent.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.finance import FinanceService


def _serialize_decimal(value: Any) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


async def build_accounting_snapshot(
    db: AsyncSession,
    as_of_date: date,
    user_id: Optional[UUID] = None,
) -> dict[str, Any]:
    """Aggregate GL accounts, transactions, and reconciliations for agent review."""
    finance = FinanceService(db)

    accounts, account_total = await finance.list_gl_accounts(is_active=True, limit=500)
    transactions, _txn_total = await finance.list_transactions(
        end_date=as_of_date,
        skip=0,
        limit=200,
    )
    reconciliations, _ = await finance.list_reconciliations(
        end_date=as_of_date,
        is_balanced=False,
        limit=50,
    )

    summary = await finance.get_financial_summary(as_of_date)
    trial_balance = await finance.get_trial_balance(as_of_date)
    if trial_balance is None and user_id is not None:
        trial_balance = await finance.generate_trial_balance(as_of_date, user_id)

    tb_payload = None
    if trial_balance:
        tb_payload = {
            "as_of_date": trial_balance.as_of_date.isoformat(),
            "total_debits": _serialize_decimal(trial_balance.total_debits),
            "total_credits": _serialize_decimal(trial_balance.total_credits),
            "is_balanced": trial_balance.is_balanced,
        }

    summary_payload = None
    if summary:
        summary_payload = {
            "as_of_date": summary.as_of_date.isoformat(),
            "assets_total": _serialize_decimal(summary.assets_total),
            "liabilities_total": _serialize_decimal(summary.liabilities_total),
            "equity_total": _serialize_decimal(summary.equity_total),
            "revenue_total": _serialize_decimal(summary.revenue_total),
            "expense_total": _serialize_decimal(summary.expense_total),
            "net_income": _serialize_decimal(summary.net_income),
        }

    return {
        "as_of_date": as_of_date.isoformat(),
        "gl_account_count": account_total,
        "gl_accounts": [
            {
                "id": a.id,
                "code": a.code,
                "name": a.name,
                "account_type": a.account_type,
                "balance": _serialize_decimal(a.balance),
                "requires_reconciliation": a.requires_reconciliation,
            }
            for a in accounts
        ],
        "financial_summary": summary_payload,
        "trial_balance": tb_payload,
        "recent_transactions": [
            {
                "id": t.id,
                "gl_account_id": t.gl_account_id,
                "date": t.date.isoformat() if t.date else None,
                "amount": _serialize_decimal(t.amount),
                "transaction_type": t.transaction_type,
                "description": t.description,
                "reference": t.reference,
                "source": t.source,
                "is_reconciled": t.is_reconciled,
                "created_by": str(t.created_by) if t.created_by else None,
            }
            for t in transactions
        ],
        "unbalanced_reconciliations": [
            {
                "id": r.id,
                "gl_account_id": r.gl_account_id,
                "reconciliation_date": r.reconciliation_date.isoformat(),
                "difference": _serialize_decimal(r.difference),
            }
            for r in reconciliations
        ],
    }

__all__ = ["build_accounting_snapshot"]
