"""
QuickBooks GL Account mapping service for Estate Manager.

This module provides mapping between QuickBooks GL accounts and Estate Manager
financial categories, supporting account reconciliation and transaction import.
"""

from typing import Any, Optional

from pydantic import BaseModel


class GLAccountMapping(BaseModel):
    """Configuration for mapping QuickBooks GL accounts to Estate accounts."""

    qb_account_id: str
    qb_account_name: str
    qb_account_type: str
    estate_account_type: str  # income, expense, asset, liability
    estate_category: str  # maintenance, security, utilities, etc.
    mapping_type: str = "direct"  # direct, calculated, manual_review


class GLMappingService:
    """
    Service for GL account mapping and transaction categorization.

    Handles:
    - QuickBooks account mapping to estate categories
    - Transaction type mapping
    - Default account mappings for Kenyan estates
    - Account validation and reconciliation
    """

    def __init__(self):
        self.mappings: dict[str, GLAccountMapping] = {}
        self._setup_default_mappings()

    def _setup_default_mappings(self):
        """Set up default mappings for Kenyan estate GL accounts."""
        # Income accounts
        self.mappings["400"] = GLAccountMapping(
            qb_account_id="400",
            qb_account_name="Maintenance Fees",
            qb_account_type="Income",
            estate_account_type="income",
            estate_category="maintenance",
        )
        self.mappings["401"] = GLAccountMapping(
            qb_account_id="401",
            qb_account_name="Service Charges",
            qb_account_type="Income",
            estate_account_type="income",
            estate_category="service_charges",
        )
        self.mappings["402"] = GLAccountMapping(
            qb_account_id="402",
            qb_account_name="Late Payment Penalties",
            qb_account_type="Income",
            estate_account_type="income",
            estate_category="penalties",
        )

        # Expense accounts
        self.mappings["600"] = GLAccountMapping(
            qb_account_id="600",
            qb_account_name="Security Services",
            qb_account_type="Expense",
            estate_account_type="expense",
            estate_category="security",
        )
        self.mappings["601"] = GLAccountMapping(
            qb_account_id="601",
            qb_account_name="Maintenance Contractor",
            qb_account_type="Expense",
            estate_account_type="expense",
            estate_category="maintenance",
        )
        self.mappings["602"] = GLAccountMapping(
            qb_account_id="602",
            qb_account_name="Utilities",
            qb_account_type="Expense",
            estate_account_type="expense",
            estate_category="utilities",
        )
        self.mappings["603"] = GLAccountMapping(
            qb_account_id="603",
            qb_account_name="Insurance",
            qb_account_type="Expense",
            estate_account_type="expense",
            estate_category="insurance",
        )
        self.mappings["604"] = GLAccountMapping(
            qb_account_id="604",
            qb_account_name="Administrative Expenses",
            qb_account_type="Expense",
            estate_account_type="expense",
            estate_category="administrative",
        )

    def get_mapping(self, qb_account_id: str) -> Optional[GLAccountMapping]:
        """
        Get mapping for a QuickBooks account.

        Args:
            qb_account_id: QuickBooks account ID

        Returns:
            GLAccountMapping or None
        """
        return self.mappings.get(qb_account_id)

    def get_mapping_by_name(self, account_name: str) -> Optional[GLAccountMapping]:
        """
        Get mapping by QuickBooks account name.

        Args:
            account_name: QuickBooks account name

        Returns:
            GLAccountMapping or None
        """
        for mapping in self.mappings.values():
            if account_name.lower() in mapping.qb_account_name.lower():
                return mapping
        return None

    def map_transaction(
        self,
        transaction: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Map a QuickBooks transaction to estate format.

        Args:
            transaction: QuickBooks transaction data

        Returns:
            Mapped transaction ready for estate import
        """
        account_id = transaction.get("account_id", "")
        mapping = self.get_mapping(account_id)

        mapped = {
            "qb_transaction_id": transaction.get("id"),
            "qb_txn_type": transaction.get("txn_type"),
            "qb_account_id": account_id,
            "qb_account_name": transaction.get("account_name", ""),
            "amount": transaction.get("amount", 0),
            "transaction_date": transaction.get("date"),
            "description": transaction.get("description", ""),
            "reference_number": transaction.get("reference_number"),
            "needs_review": False,
            "estate_category": "uncategorized",
            "estate_account_type": "uncategorized",
        }

        if mapping:
            mapped["estate_category"] = mapping.estate_category
            mapped["estate_account_type"] = mapping.estate_account_type
        else:
            mapped["needs_review"] = True

        return mapped

    def validate_mapping(
        self,
        account_id: str,
        estate_type: str,
        estate_category: str,
    ) -> bool:
        """
        Validate account mapping consistency.

        Args:
            account_id: QuickBooks account ID
            estate_type: Expected estate account type
            estate_category: Expected estate category

        Returns:
            True if mapping is valid
        """
        mapping = self.get_mapping(account_id)
        if not mapping:
            return False

        return (
            mapping.estate_account_type == estate_type
            and mapping.estate_category == estate_category
        )

    def get_categories_for_type(self, account_type: str) -> list[str]:
        """
        Get available categories for an account type.

        Args:
            account_type: Income, expense, asset, or liability

        Returns:
            List of available categories
        """
        categories = list(set(
            m.estate_category
            for m in self.mappings.values()
            if m.estate_account_type == account_type
        ))
        return sorted(categories)

    def register_mapping(self, mapping: GLAccountMapping):
        """
        Register a custom account mapping.

        Args:
            mapping: GLAccountMapping configuration
        """
        self.mappings[mapping.qb_account_id] = mapping


# Global GL mapping service instance
gl_mapping_service = GLMappingService()


__all__ = ["GLAccountMapping", "GLMappingService", "gl_mapping_service"]