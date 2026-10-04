"""
Accounting Agent — certified-accountant style review for Estate Manager GL data.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from .accounting_principles import (
    ACCOUNTING_PRINCIPLES,
    CERTIFIED_ACCOUNTANT_SYSTEM_PROMPT,
)
from app.ai.utils import parse_agent_json
from app.core.ai_config import openai_client
from app.core.circuit_breaker import with_circuit_breaker


def _decimal(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except Exception:
        return Decimal("0")


class AccountingAgent:
    """
    Specialist agent applying certified accountant principles to estate books.

    Combines deterministic control tests with LLM narrative for board-ready output.
    """

    DEFAULT_MATERIALITY_KES = Decimal("50000")

    def __init__(self, materiality_kes: Optional[Decimal] = None):
        self.materiality_kes = materiality_kes or self.DEFAULT_MATERIALITY_KES
        self.system_prompt = CERTIFIED_ACCOUNTANT_SYSTEM_PROMPT

    def list_principles(self) -> list[dict[str, str]]:
        return list(ACCOUNTING_PRINCIPLES)

    def run_control_tests(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        """Deterministic checks aligned with professional accounting practice."""
        summary = snapshot.get("financial_summary") or {}
        assets = _decimal(summary.get("assets_total"))
        liabilities = _decimal(summary.get("liabilities_total"))
        equity = _decimal(summary.get("equity_total"))
        revenue = _decimal(summary.get("revenue_total"))
        expenses = _decimal(summary.get("expense_total"))
        net_income = _decimal(summary.get("net_income"))

        equation_lhs = assets
        equation_rhs = liabilities + equity
        equation_delta = abs(equation_lhs - equation_rhs)
        equation_ok = equation_delta <= Decimal("0.01")

        tb = snapshot.get("trial_balance") or {}
        tb_balanced = bool(tb.get("is_balanced", False))

        transactions = snapshot.get("recent_transactions") or []
        findings: list[dict[str, Any]] = []

        if not equation_ok:
            findings.append(
                {
                    "control": "accounting_equation",
                    "principle": "double_entry",
                    "severity": "high",
                    "message": (
                        f"Assets ({assets}) do not equal liabilities + equity ({equation_rhs}); "
                        f"variance {equation_delta}."
                    ),
                }
            )

        if tb and not tb_balanced:
            findings.append(
                {
                    "control": "trial_balance",
                    "principle": "double_entry",
                    "severity": "critical",
                    "message": "Trial balance is out of balance; debits do not equal credits.",
                }
            )

        unreconciled = [t for t in transactions if not t.get("is_reconciled")]
        if unreconciled:
            findings.append(
                {
                    "control": "bank_reconciliation",
                    "principle": "internal_control",
                    "severity": "medium" if len(unreconciled) < 10 else "high",
                    "message": f"{len(unreconciled)} recent transaction(s) not marked reconciled.",
                }
            )

        missing_ref = [t for t in transactions if not (t.get("reference") or "").strip()]
        if missing_ref:
            findings.append(
                {
                    "control": "audit_trail",
                    "principle": "internal_control",
                    "severity": "medium",
                    "message": f"{len(missing_ref)} transaction(s) lack reference numbers.",
                }
            )

        for txn in transactions:
            amount = abs(_decimal(txn.get("amount")))
            if amount >= self.materiality_kes:
                findings.append(
                    {
                        "control": "materiality",
                        "principle": "materiality",
                        "severity": "medium",
                        "message": (
                            f"Material transaction {txn.get('id')}: KES {amount} "
                            "requires supporting documentation and approval."
                        ),
                        "transaction_id": txn.get("id"),
                    }
                )

        unbalanced_recons = snapshot.get("unbalanced_reconciliations") or []
        for recon in unbalanced_recons:
            findings.append(
                {
                    "control": "reconciliation",
                    "principle": "internal_control",
                    "severity": "high",
                    "message": (
                        f"Reconciliation {recon.get('id')} for account {recon.get('gl_account_id')} "
                        f"has difference {recon.get('difference')}."
                    ),
                }
            )

        # Net income vs revenue - expense (sanity)
        computed_net = revenue - expenses
        if abs(computed_net - net_income) > Decimal("0.01") and summary:
            findings.append(
                {
                    "control": "income_statement",
                    "principle": "matching",
                    "severity": "medium",
                    "message": "Reported net income does not match revenue minus expenses in summary.",
                }
            )

        passed = not any(f["severity"] in {"high", "critical"} for f in findings)

        return {
            "materiality_threshold_kes": float(self.materiality_kes),
            "accounting_equation_balanced": equation_ok,
            "equation_variance_kes": float(equation_delta),
            "trial_balance_balanced": tb_balanced,
            "control_findings": findings,
            "controls_passed": passed,
            "tested_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("accounting")
    async def review_books(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        """Full period review: controls + professional narrative."""
        controls = self.run_control_tests(snapshot)

        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Perform a certified-accountant style review of these estate books.

Snapshot (JSON):
{snapshot}

Control test results (JSON):
{controls}

Return JSON with:
- executive_summary (string)
- overall_opinion (clean | qualified | adverse | disclaimer)
- strengths (list of strings)
- weaknesses (list of strings)
- recommendations (list of {{priority, action, owner_role}})
- disclosure_notes (list of strings for AGM / board pack)
- principles_applied (list of principle ids from double_entry, accrual, matching, etc.)
""",
            },
        ]

        llm_part = await parse_agent_json(
            await openai_client.chat_completion(messages),
            {
                "executive_summary": "Automated control tests completed; LLM review unavailable.",
                "overall_opinion": "qualified" if not controls.get("controls_passed") else "clean",
                "strengths": [],
                "weaknesses": [f["message"] for f in controls.get("control_findings", [])[:5]],
                "recommendations": [],
                "disclosure_notes": [],
                "principles_applied": [p["id"] for p in ACCOUNTING_PRINCIPLES[:6]],
            },
        )

        return {
            "controls": controls,
            "professional_review": llm_part,
            "principles_reference": self.list_principles(),
            "reviewed_at": datetime.utcnow().isoformat(),
        }

    @with_circuit_breaker("accounting")
    async def review_journal_entry(self, entry: dict[str, Any]) -> dict[str, Any]:
        """Validate a proposed journal entry against double-entry rules."""
        lines = entry.get("lines") or []
        total_debit = sum(_decimal(line.get("debit", 0)) for line in lines)
        total_credit = sum(_decimal(line.get("credit", 0)) for line in lines)
        balanced = abs(total_debit - total_credit) <= Decimal("0.01")

        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Review this proposed journal entry for an estate management entity.

Entry:
{entry}

Debits total: {total_debit}, Credits total: {total_credit}, Balanced: {balanced}

Return JSON with:
- approved (boolean)
- issues (list of strings)
- suggested_memo (string)
- accounts_affected (list)
- control_notes (list)
""",
            },
        ]

        parsed = await parse_agent_json(
            await openai_client.chat_completion(messages),
            {
                "approved": balanced and len(lines) >= 2,
                "issues": [] if balanced else ["Debits and credits are not equal."],
                "suggested_memo": entry.get("description") or "",
                "accounts_affected": [line.get("account_code") for line in lines],
                "control_notes": [],
            },
        )
        parsed["mathematically_balanced"] = balanced
        parsed["total_debit"] = float(total_debit)
        parsed["total_credit"] = float(total_credit)
        return parsed

    @with_circuit_breaker("accounting")
    async def period_close_checklist(
        self,
        period_label: str,
        snapshot: dict[str, Any],
    ) -> dict[str, Any]:
        """Generate month/quarter/year-end close checklist."""
        controls = self.run_control_tests(snapshot)
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"""Build a period-end close checklist for {period_label}.

Books snapshot:
{snapshot}

Control results:
{controls}

Return JSON with checklist (list of {{step, responsible, completed_hint, principle_id}}),
hard_close_blockers (list), and estimated_days_to_close (number).
""",
            },
        ]
        return await parse_agent_json(
            await openai_client.chat_completion(messages),
            {
                "checklist": [
                    {
                        "step": "Reconcile all bank and M-Pesa clearing accounts",
                        "responsible": "Finance Officer",
                        "completed_hint": "All reconciliations balanced",
                        "principle_id": "internal_control",
                    },
                    {
                        "step": "Post accruals for unpaid but incurred expenses",
                        "responsible": "Accountant",
                        "completed_hint": "Accrual journal approved",
                        "principle_id": "accrual",
                    },
                    {
                        "step": "Review trial balance and financial summary",
                        "responsible": "Accountant",
                        "completed_hint": "Trial balance balanced",
                        "principle_id": "double_entry",
                    },
                ],
                "hard_close_blockers": [
                    f["message"]
                    for f in controls.get("control_findings", [])
                    if f.get("severity") in {"high", "critical"}
                ],
                "estimated_days_to_close": 5,
            },
        )


accounting_agent = AccountingAgent()

__all__ = ["AccountingAgent", "accounting_agent"]
