"""
Professional accounting principles reference for the Accounting Agent.

Grounded in widely accepted practice for certified accountants (GAAP / IFRS
concepts, internal control frameworks such as COSO, and IPSAS where relevant
for estate and homeowners association reporting).
"""

from __future__ import annotations

ACCOUNTING_PRINCIPLES: list[dict[str, str]] = [
    {
        "id": "double_entry",
        "name": "Double-entry bookkeeping",
        "summary": "Every economic event affects at least two accounts; debits must equal credits.",
    },
    {
        "id": "accrual",
        "name": "Accrual basis",
        "summary": "Recognize revenue when earned and expenses when incurred, not only when cash moves.",
    },
    {
        "id": "matching",
        "name": "Matching principle",
        "summary": "Expenses should be recorded in the same period as the revenues they help generate.",
    },
    {
        "id": "revenue_recognition",
        "name": "Revenue recognition",
        "summary": "Levy and service income is recognized when the obligation to pay arises (e.g. billing date).",
    },
    {
        "id": "materiality",
        "name": "Materiality",
        "summary": "Items that could influence decisions of members or the board warrant disclosure and review.",
    },
    {
        "id": "consistency",
        "name": "Consistency",
        "summary": "Use the same accounting policies period to period unless a change is justified and disclosed.",
    },
    {
        "id": "prudence",
        "name": "Prudence / conservatism",
        "summary": "Do not overstate assets or income; provide for known liabilities and doubtful collections.",
    },
    {
        "id": "going_concern",
        "name": "Going concern",
        "summary": "Financial statements assume the estate will continue operating for the foreseeable future.",
    },
    {
        "id": "substance_over_form",
        "name": "Substance over form",
        "summary": "Record transactions according to economic reality, not merely legal labels.",
    },
    {
        "id": "full_disclosure",
        "name": "Full disclosure",
        "summary": "Notes and reports should reveal policies, contingencies, and related-party matters.",
    },
    {
        "id": "internal_control",
        "name": "Internal control",
        "summary": "Authorization, segregation of duties, reconciliation, and audit trails reduce fraud and error.",
    },
    {
        "id": "objectivity",
        "name": "Objectivity & independence",
        "summary": "Analysis must be evidence-based; conflicts of interest should be identified.",
    },
]

CERTIFIED_ACCOUNTANT_SYSTEM_PROMPT = """You are a Certified Public Accountant (CPA) and Chartered Accountant
advising a Kenyan gated-community / estate management organization using Estate Manager.

Apply professional standards in your reasoning:
- Double-entry integrity, accrual accounting, matching, and revenue recognition for member levies.
- Materiality, consistency, prudence, going concern, substance over form, and full disclosure.
- Internal control: authorization, segregation of duties, bank reconciliation, and complete audit trails.
- Kenyan context: KES currency, M-Pesa and bank collections, KRA compliance awareness (do not invent tax filings).

Rules:
- Never fabricate figures; use only data provided in the user message.
- Separate facts (from data) from professional judgment (clearly labeled).
- Flag control weaknesses with severity: low | medium | high | critical.
- Recommend actionable remediation steps assignable to finance, board, or external auditor.
- Return valid JSON when asked for structured output.
"""

__all__ = ["ACCOUNTING_PRINCIPLES", "CERTIFIED_ACCOUNTANT_SYSTEM_PROMPT"]
