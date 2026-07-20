"""
Excel sheet mapping engine for Estate Manager.

This module provides mapping between Excel columns and database fields,
supporting transformations, validations, and default values.
"""

from typing import Any, Optional

from pydantic import BaseModel, Field


class SheetMapping(BaseModel):
    """Configuration for mapping an Excel sheet to database table."""

    sheet_name: str = Field(..., description="Excel sheet name")
    target_table: str = Field(..., description="Target database table")
    field_mappings: dict[str, str] = Field(
        ..., description="Excel column -> Database field mapping"
    )
    transformations: Optional[dict[str, str]] = Field(
        default=None, description="Column transformations to apply"
    )
    defaults: Optional[dict[str, Any]] = Field(
        default=None, description="Default values for fields"
    )
    validations: Optional[dict[str, Any]] = Field(
        default=None, description="Validation rules for fields"
    )


class SheetMappingEngine:
    """
    Engine for mapping Excel sheet data to database records.

    Handles:
    - Column to field mapping
    - Data transformations
    - Default value injection
    - Validation rules application
    - Type conversion
    """

    def __init__(self):
        self.mappings: dict[str, SheetMapping] = {}
        self._setup_default_mappings()

    def _setup_default_mappings(self):
        """Set up default mappings for standard estate sheets."""
        # Member data mapping
        self.mappings["Members"] = SheetMapping(
            sheet_name="Members",
            target_table="members",
            field_mappings={
                "Member ID": "member_id",
                "First Name": "first_name",
                "Last Name": "last_name",
                "Phone": "phone_number",
                "Email": "email",
                "Unit Number": "unit_number",
                "KRA PIN": "kra_pin",
                "National ID": "national_id",
                "Family Size": "family_size",
            },
            defaults={"is_active": True, "status": "resident"},
        )

        # Property data mapping
        self.mappings["Properties"] = SheetMapping(
            sheet_name="Properties",
            target_table="plots",
            field_mappings={
                "Plot Number": "plot_number",
                "Size (sq m)": "size_sqm",
                "Property Type": "property_type",
                "Owner Name": "owner_name",
                "Owner Contact": "owner_phone",
            },
            defaults={"status": "available"},
        )

        # Financial data mapping
        self.mappings["Payments"] = SheetMapping(
            sheet_name="Payments",
            target_table="payments",
            field_mappings={
                "Date": "payment_date",
                "Member ID": "member_id",
                "Amount": "amount",
                "Method": "payment_method",
                "Reference": "reference_number",
            },
            validations={
                "amount": {"min": 0, "max": 1000000},
            },
        )

        # Maintenance mapping
        self.mappings["Maintenance"] = SheetMapping(
            sheet_name="Maintenance",
            target_table="maintenance_requests",
            field_mappings={
                "Request Date": "created_at",
                "Unit Number": "unit_number",
                "Issue Type": "category",
                "Description": "description",
                "Priority": "priority",
            },
            defaults={"status": "pending"},
        )

    def get_mapping(self, sheet_name: str) -> Optional[SheetMapping]:
        """
        Get mapping configuration for a sheet.

        Args:
            sheet_name: Excel sheet name

        Returns:
            SheetMapping or None if not found
        """
        return self.mappings.get(sheet_name)

    def map_row(
        self,
        sheet_name: str,
        row: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Map a row of Excel data to database fields.

        Args:
            sheet_name: Excel sheet name
            row: Row data from Excel

        Returns:
            Mapped row data ready for database insertion
        """
        mapping = self.mappings.get(sheet_name)
        if not mapping:
            return row

        mapped_row = {}

        # Apply field mappings
        for excel_col, db_field in mapping.field_mappings.items():
            if excel_col in row:
                value = row[excel_col]
                # Apply transformation if defined
                if mapping.transformations and excel_col in mapping.transformations:
                    value = self._apply_transformation(
                        value, mapping.transformations[excel_col]
                    )
                mapped_row[db_field] = value

        # Apply defaults
        if mapping.defaults:
            for field, default_value in mapping.defaults.items():
                if field not in mapped_row:
                    mapped_row[field] = default_value

        return mapped_row

    def _apply_transformation(
        self,
        value: Any,
        transformation: str,
    ) -> Any:
        """Apply a transformation to a value."""
        if transformation == "uppercase":
            return str(value).upper() if value else value
        elif transformation == "lowercase":
            return str(value).lower() if value else value
        elif transformation == "title_case":
            return str(value).title() if value else value
        elif transformation.startswith("date:"):
            # Date format transformation
            return self._transform_date(value, transformation.split(":", 1)[1])
        elif transformation.startswith("phone:"):
            return self._format_phone(value)
        return value

    def _transform_date(self, value: Any, target_format: str) -> Optional[str]:
        """Transform date to specified format."""
        if not value:
            return None

        from datetime import datetime

        # Try to parse various date formats
        for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"]:
            try:
                dt = datetime.strptime(str(value), fmt)
                if target_format == "iso":
                    return dt.isoformat()
                return str(value)
            except ValueError:
                continue
        return str(value)

    def _format_phone(self, value: Any) -> Optional[str]:
        """Format phone number to Kenyan format."""
        if not value:
            return None

        # Remove non-digits
        digits = "".join(filter(str.isdigit, str(value)))

        # Ensure starts with 254 for Kenyan numbers
        if len(digits) == 9 and digits.startswith("7"):
            return f"254{digits}"
        elif len(digits) == 10 and digits.startswith("07"):
            return f"254{digits[1:]}"
        return str(value)

    def validate_row(
        self,
        sheet_name: str,
        row: dict[str, Any],
    ) -> list[str]:
        """
        Validate a mapped row against validation rules.

        Args:
            sheet_name: Excel sheet name
            row: Mapped row data

        Returns:
            List of validation errors
        """
        errors = []
        mapping = self.mappings.get(sheet_name)
        if not mapping or not mapping.validations:
            return errors

        for field, rules in mapping.validations.items():
            if field not in row:
                continue

            value = row[field]

            if "min" in rules and value < rules["min"]:
                errors.append(f"{field} below minimum: {value} < {rules['min']}")

            if "max" in rules and value > rules["max"]:
                errors.append(f"{field} exceeds maximum: {value} > {rules['max']}")

            if "required" in rules and rules["required"] and not value:
                errors.append(f"{field} is required but empty")

        return errors

    def register_mapping(self, mapping: SheetMapping):
        """
        Register a custom sheet mapping.

        Args:
            mapping: SheetMapping configuration
        """
        self.mappings[mapping.sheet_name] = mapping


# Global mapping engine instance
mapping_engine = SheetMappingEngine()


__all__ = ["SheetMapping", "SheetMappingEngine", "mapping_engine"]