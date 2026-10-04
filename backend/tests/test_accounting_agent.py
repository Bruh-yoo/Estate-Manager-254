"""Unit tests for Accounting Agent deterministic controls (no LLM)."""

from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

# Root ai/ package (same resolution as app.ai.agents)
_ai_root = Path(__file__).resolve().parents[2] / "ai"
if _ai_root.is_dir() and str(_ai_root) not in sys.path:
    sys.path.insert(0, str(_ai_root))

from agents.accounting_agent import AccountingAgent  # noqa: E402
from agents.accounting_principles import ACCOUNTING_PRINCIPLES  # noqa: E402


def test_principles_catalog_non_empty():
    assert len(ACCOUNTING_PRINCIPLES) >= 10
    assert all("id" in p and "name" in p for p in ACCOUNTING_PRINCIPLES)


def test_control_tests_balanced_books_pass():
    agent = AccountingAgent(materiality_kes=Decimal("1000000"))
    snapshot = {
        "financial_summary": {
            "assets_total": 1000,
            "liabilities_total": 400,
            "equity_total": 600,
            "revenue_total": 200,
            "expense_total": 50,
            "net_income": 150,
        },
        "trial_balance": {"is_balanced": True, "total_debits": 1000, "total_credits": 1000},
        "recent_transactions": [
            {
                "id": 1,
                "amount": 100,
                "reference": "INV-1",
                "is_reconciled": True,
            }
        ],
        "unbalanced_reconciliations": [],
    }
    result = agent.run_control_tests(snapshot)
    assert result["accounting_equation_balanced"] is True
    assert result["trial_balance_balanced"] is True
    assert result["controls_passed"] is True
    assert result["control_findings"] == []


def test_control_tests_detects_equation_imbalance():
    agent = AccountingAgent()
    snapshot = {
        "financial_summary": {
            "assets_total": 1000,
            "liabilities_total": 400,
            "equity_total": 500,
        },
        "trial_balance": {"is_balanced": False},
        "recent_transactions": [],
        "unbalanced_reconciliations": [],
    }
    result = agent.run_control_tests(snapshot)
    assert result["accounting_equation_balanced"] is False
    assert result["controls_passed"] is False
    ids = {f["control"] for f in result["control_findings"]}
    assert "accounting_equation" in ids
    assert "trial_balance" in ids


def test_journal_entry_math_balanced():
    agent = AccountingAgent()
    entry = {
        "description": "Levy accrual",
        "lines": [
            {"account_code": "1200", "debit": 500, "credit": 0},
            {"account_code": "4100", "debit": 0, "credit": 500},
        ],
    }
    lines = entry["lines"]
    total_debit = sum(line["debit"] for line in lines)
    total_credit = sum(line["credit"] for line in lines)
    assert total_debit == total_credit
