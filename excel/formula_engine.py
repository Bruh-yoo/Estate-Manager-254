"""
Excel formula resolution engine.

Parses and resolves Excel formulas for migration to database calculations.
"""

import re
from decimal import Decimal
from typing import Any, Dict, Optional
from datetime import datetime


class FormulaEngine:
    """
    Resolves Excel formulas to Python/database equivalents.
    
    Handles:
    - IF statements
    - SUM, SUMIF, SUMIFS
    - COUNT, COUNTIF, COUNTIFS
    - Arithmetic operations
    - Cell references (A1, R1C1 styles)
    """
    
    # Kenyan Shilling currency
    KSH_SYMBOL = "KSh"
    
    def __init__(self, sheet_data: Optional[Dict[str, Any]] = None):
        """
        Initialize formula engine.
        
        Args:
            sheet_data: Optional reference data for cell lookups
        """
        self.sheet_data = sheet_data or {}
    
    def resolve(self, value: Any, cell_reference: Optional[str] = None) -> Any:
        """
        Resolve a value, evaluating formulas if present.
        
        Args:
            value: The value or formula string
            cell_reference: Cell reference for context (e.g., "AN10")
            
        Returns:
            Resolved value
        """
        if value is None:
            return None
            
        if isinstance(value, str) and value.startswith("="):
            return self._evaluate_formula(value[1:])
            
        return value
    
    def _evaluate_formula(self, formula: str) -> Any:
        """
        Evaluate an Excel formula.
        
        Args:
            formula: Formula string without leading =
            
        Returns:
            Calculated result
        """
        formula = formula.strip()
        
        # Handle IF statements
        if formula.upper().startswith("IF("):
            return self._evaluate_if(formula)
        
        # Handle COUNTIF
        if formula.upper().startswith("COUNTIF("):
            return self._evaluate_countif(formula)
        
        # Handle SUMIF/SUMIFS
        if "SUMIF" in formula.upper():
            return self._evaluate_sumif(formula)
        
        # Handle arithmetic
        if any(op in formula for op in ["+", "-", "*", "/", "^"]):
            return self._evaluate_arithmetic(formula)
        
        # Return as-is for simple references
        return formula
    
    def _evaluate_if(self, formula: str) -> Any:
        """
        Evaluate IF formula.
        
        Pattern: IF(condition, value_if_true, value_if_false)
        """
        # Extract conditions and values
        match = re.match(
            r"IF\s*\(\s*(.+?)\s*,\s*(.+?)\s*,\s*(.+?)\s*\)$",
            formula,
            re.IGNORECASE | re.DOTALL
        )
        
        if not match:
            return None
        
        condition, true_val, false_val = match.groups()
        
        # Evaluate condition
        condition_result = self._evaluate_condition(condition)
        
        if condition_result:
            return self._clean_value(true_val)
        return self._clean_value(false_val)
    
    def _evaluate_condition(self, condition: str) -> bool:
        """
        Evaluate a condition expression.
        
        Handles:
        - Equality: '1st 160K'!AN10="paid"
        - Comparisons: amount>100000
        - AND/OR: AND(condition1, condition2)
        """
        condition = condition.strip()
        
        # Handle AND/OR
        if condition.upper().startswith("AND("):
            inner = condition[4:-1]  # Remove AND( and )
            parts = self._split_by_comma_outside_parentheses(inner)
            return all(self._evaluate_condition(p.strip()) for p in parts)
        
        if condition.upper().startswith("OR("):
            inner = condition[3:-1]  # Remove OR( and )
            parts = self._split_by_comma_outside_parentheses(inner)
            return any(self._evaluate_condition(p.strip()) for p in parts)
        
        # Handle equality
        if "=" in condition and ">" not in condition and "<" not in condition:
            left, right = condition.split("=", 1)
            left_val = self._resolve_cell_reference(left.strip().strip("'"))
            right_val = right.strip().strip("'\"")
            return str(left_val) == right_val
        
        # Handle comparisons
        if ">" in condition:
            left, right = condition.split(">", 1)
            left_val = self._resolve_cell_reference(left.strip())
            right_val = self._parse_numeric(right.strip())
            return left_val > right_val
        
        if "<" in condition:
            left, right = condition.split("<", 1)
            left_val = self._resolve_cell_reference(left.strip())
            right_val = self._parse_numeric(right.strip())
            return left_val < right_val
        
        return bool(condition)
    
    def _resolve_cell_reference(self, reference: str) -> Any:
        """
        Resolve a cell reference to its value.
        
        Pattern: 'SheetName'!A1 or just A1
        """
        # Extract sheet and cell
        sheet_match = re.match(r"'?([^']+)'?!?([A-Z]+\d+)", reference)
        if not sheet_match:
            return self._parse_numeric(reference)
        
        sheet_name, cell_ref = sheet_match.groups()
        
        if sheet_name in self.sheet_data:
            return self.sheet_data[sheet_name].get(cell_ref)
        
        return self._parse_numeric(reference)
    
    def _clean_value(self, value: str) -> Any:
        """
        Clean a value string, removing quotes and fixing formats.
        """
        value = value.strip()
        
        # Remove surrounding quotes
        if value.startswith('"') and value.endswith('"'):
            return value[1:-1]
        
        # Remove currency symbols
        if self.KSH_SYMBOL in value:
            value = value.replace(self.KSH_SYMBOL, "").replace(",", "").strip()
        
        # Try numeric conversion
        numeric_val = self._parse_numeric(value)
        if numeric_val is not None:
            return numeric_val
        
        return value
    
    def _parse_numeric(self, value: Any) -> Optional[Decimal]:
        """
        Parse a value as numeric.
        
        Returns:
            Decimal if parseable, None otherwise
        """
        if isinstance(value, (int, float)):
            return Decimal(str(value))
        
        if isinstance(value, str):
            # Remove currency and formatting
            cleaned = value.replace(",", "").replace(self.KSH_SYMBOL, "").strip()
            try:
                return Decimal(cleaned)
            except:
                pass
        
        return None
    
    def _split_by_comma_outside_parentheses(self, expression: str) -> list[str]:
        """Split by commas that aren't inside parentheses."""
        result = []
        current = ""
        depth = 0
        
        for char in expression:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == "," and depth == 0:
                result.append(current)
                current = ""
                continue
            current += char
        
        if current:
            result.append(current)
        
        return result
    
    def _evaluate_countif(self, formula: str) -> int:
        """
        Evaluate COUNTIF formula.
        
        Pattern: COUNTIF(range, criteria)
        """
        match = re.match(r"COUNTIF\s*\(\s*(.+?)\s*,\s*(.+?)\s*\)$", formula, re.IGNORECASE)
        if not match:
            return 0
        
        range_str, criteria = match.groups()
        criteria = criteria.strip().strip("'\"")
        
        # Parse the range (columns only for now)
        # This would require actual sheet data to fully evaluate
        return 0  # Placeholder - need sheet data
    
    def _evaluate_sumif(self, formula: str) -> Decimal:
        """
        Evaluate SUMIF/SUMIFS formula.
        
        Pattern: SUMIF(range, criteria, sum_range)
        """
        match = re.match(r"SUMIF\s*\(\s*(.+?)\s*,\s*(.+?)\s*,\s*(.+?)\s*\)$", formula, re.IGNORECASE)
        if not match:
            return Decimal("0")
        
        range_str, criteria, sum_range = match.groups()
        return Decimal("0")  # Placeholder
    
    def _evaluate_arithmetic(self, formula: str) -> Optional[Decimal]:
        """
        Evaluate arithmetic expression.
        
        Handles: 1+2, A1+B1, etc.
        """
        # Replace ^ with ** for Python
        formula = formula.replace("^", "**")
        
        # Extract numbers and operators
        nums = re.findall(r"[\d,]+\.?\d*", formula)
        
        if nums:
            try:
                # This is a simplified evaluation
                cleaned = formula
                for match in re.finditer(r"[\d,]+\.?\d*", formula):
                    val = match.group().replace(",", "")
                    cleaned = cleaned.replace(match.group(), val, 1)
                # Don't actually eval - return placeholder
                return Decimal("0")
            except:
                pass
        
        return None


# Global instance
formula_engine = FormulaEngine()


__all__ = ["FormulaEngine", "formula_engine"]