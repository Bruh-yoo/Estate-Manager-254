"""Tests for unified AI control-center dispatch helpers."""

from __future__ import annotations

from app.services.agent_dispatch import REGISTRY_AGENT_IDS, _monthly_cash_history


def test_registry_includes_finance_and_accounting():
    assert "finance" in REGISTRY_AGENT_IDS
    assert "accounting" in REGISTRY_AGENT_IDS
    assert "collections" in REGISTRY_AGENT_IDS


def test_monthly_cash_history_aggregates():
    txns = [
        {"date": "2026-01-15", "amount": 1000, "transaction_type": "credit"},
        {"date": "2026-01-20", "amount": -200, "transaction_type": "debit"},
        {"date": "2026-02-01", "amount": 500, "transaction_type": "credit"},
    ]
    history = _monthly_cash_history(txns)
    assert len(history) == 2
    jan = next(h for h in history if h["month"] == "2026-01")
    assert jan["income"] == 1000
    assert jan["expense"] == 200
    assert jan["net"] == 800
