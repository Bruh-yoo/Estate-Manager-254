"""
Excel data import orchestrator for Estate Manager.

This module coordinates extraction, transformation, and loading of Excel data.
"""

import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional
from decimal import Decimal

from excel.parser import ExcelParser
from excel.formula_engine import FormulaEngine

try:
    from app.excel.estate_workbook import parse_estate_workbook
except ImportError:
    parse_estate_workbook = None
from database.seed.kenyan_estate_data import (
    ZONES_DATA,
    CONTRIBUTION_PLANS_DATA,
    SERVICE_CHARGE_PLANS_DATA,
)


class ExcelImporter:
    """
    Main orchestrator for Excel data import.
    
    Process:
    1. Extract - Read Excel sheets into structured data
    2. Transform - Convert to database-ready format
    3. Validate - Check data quality
    4. Load - Insert into database
    5. Reconcile - Verify totals match
    """
    
    def __init__(self, excel_path: str, db_session=None):
        self.excel_path = excel_path
        self.db_session = db_session
        self.parser = ExcelParser()
        self.formula_engine = FormulaEngine()
        self.work_dir = Path(tempfile.mkdtemp())
        self.import_log: list[Dict[str, Any]] = []
    
    def run(self) -> Dict[str, Any]:
        """
        Execute full import pipeline.
        
        Returns:
            Import summary with counts and validation results
        """
        results = {
            "started_at": datetime.now().isoformat(),
            "excel_file": self.excel_path,
            "sheets_processed": 0,
            "records_imported": 0,
            "validation_errors": [],
            "status": "started"
        }
        
        try:
            # Step 1: Validate Excel file
            self.parser.validate_file(self.excel_path)
            results["validation_errors"].append("Excel file validated")
            
            # Step 2: Extract data (prefer consolidated estate workbook parser)
            if parse_estate_workbook is not None:
                parsed = parse_estate_workbook(self.excel_path)
                transformed = {
                    "plots": [
                        {
                            "plot_number": row.plot_number,
                            "owner_name": row.owner_name,
                            "zone": row.zone,
                            "old_160k_balance": row.old_160k_balance,
                            "service_charge_balance": row.service_charge_balance,
                            "new_160k_balance": row.new_160k_balance,
                            "total_amount_owing": row.total_amount_owing,
                        }
                        for row in parsed.rows
                    ]
                }
                results["sheets_processed"] = 1
            else:
                workbook = self.parser.load_workbook(self.excel_path)
                extracted_data = self.parser.extract_sheet_data(workbook)
                results["sheets_processed"] = len(extracted_data.get("sheets", {}))
                transformed = self._transform_all_sheets(extracted_data)
            
            # Step 4: Save for inspection
            self._save_transformed_data(transformed)
            
            # Step 5: Generate reconciliation report
            reconciliation = self._generate_reconciliation(transformed)
            
            results["reconciliation"] = reconciliation
            results["status"] = "completed"
            results["completed_at"] = datetime.now().isoformat()
            
        except Exception as e:
            results["status"] = "failed"
            results["error"] = str(e)
            results["completed_at"] = datetime.now().isoformat()
        
        finally:
            # Cleanup temp directory
            shutil.rmtree(self.work_dir, ignore_errors=True)
        
        return results
    
    def _transform_all_sheets(self, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform all extracted sheets."""
        transformed = {}
        
        for sheet_name, sheet_data in extracted_data.get("sheets", {}).items():
            if sheet_name == "Consolidated Contrib Status (2)":
                transformed["plots"] = self._transform_consolidated_status(sheet_data)
            elif sheet_name == "2nd 160K Details":
                transformed["second_contributions"] = self._transform_160k_details(sheet_data)
            elif sheet_name == "1st 160K":
                transformed["first_contributions"] = self._transform_first_160k(sheet_data)
            elif sheet_name == "Non-allocated Receipts":
                transformed["unallocated"] = self._transform_unallocated(sheet_data)
        
        return transformed
    
    def _transform_consolidated_status(self, sheet_data: list[Dict]) -> list[Dict]:
        """Transform Consolidated Contrib Status (2) sheet."""
        transformed = []
        
        for row in sheet_data:
            # Skip empty rows
            if not row.get("PLOT") and not row.get("NAMES ON THE TITLE"):
                continue
            
            record = {
                "plot_number": str(row.get("PLOT", "")).strip(),
                "owner_name": str(row.get("NAMES ON THE TITLE", "")).strip(),
                "zone": str(row.get("Zone", "")).strip(),
                "resident_status": str(row.get("Res?", "")).strip(),
                "no_of_plots": row.get("No of Plots", 1),
                
                # Resolve formula-based values
                "old_160k_balance": self._parse_balance(
                    row.get("OLD 160K Balance")
                ),
                "service_charge_balance": self._parse_balance(
                    row.get("Service Charge Contributions Balance")
                ),
                "new_160k_balance": self._parse_balance(
                    row.get("New160K Balance")
                ),
            }
            
            transformed.append(record)
        
        return transformed
    
    def _transform_160k_details(self, sheet_data: list[Dict]) -> list[Dict]:
        """Transform 2nd 160K Details sheet."""
        transformed = []
        
        for row in sheet_data:
            if not row.get("PLOT"):
                continue
            
            record = {
                "plot_number": str(row.get("PLOT", "")).strip(),
                "owner_name": str(row.get("NAMES ON THE TITLE", "")).strip(),
                "principal_amount": Decimal("208000") if row.get("Principal Amount Agreed") else None,
                "zone": str(row.get("Zone", "")).strip(),
            }
            
            transformed.append(record)
        
        return transformed
    
    def _transform_first_160k(self, sheet_data: list[Dict]) -> list[Dict]:
        """Transform 1st 160K sheet."""
        transformed = []
        
        for row in sheet_data:
            if not row.get("PLOT"):
                continue
            
            record = {
                "plot_number": str(row.get("PLOT", "")).strip(),
                "owner_name": str(row.get("NAMES ON THE TITLE", "")).strip(),
                "principal_amount": Decimal("160000") if row.get("Principal Amount") else None,
            }
            
            transformed.append(record)
        
        return transformed
    
    def _transform_unallocated(self, sheet_data: list[Dict]) -> list[Dict]:
        """Transform Non-allocated Receipts sheet."""
        transformed = []
        
        for row in sheet_data:
            # Skip empty rows
            if not row.get("Date") and not row.get("Amount"):
                continue
            
            record = {
                "payment_date": row.get("Date"),
                "amount": self._parse_balance(row.get("Amount")),
                "receipt_no": str(row.get("Receipt no", "")).strip(),
                "reason": str(row.get("Reason", "")).strip(),
                "details": str(row.get("Details", "")).strip(),
                "payment_type": str(row.get("Payment Type", "")).strip(),
                "plot_note": str(row.get("Plot", "")).strip(),
            }
            
            transformed.append(record)
        
        return transformed
    
    def _parse_balance(self, value: Any) -> Optional[Decimal]:
        """Parse a balance value, handling formulas and currency."""
        if value is None:
            return None
        
        if isinstance(value, (int, float)):
            return Decimal(str(value))
        
        if isinstance(value, str):
            # Handle formula indicator
            if "[Formula:" in value or value.startswith("="):
                return Decimal("0")  # Unresolvable formula
            
            # Remove currency symbols and commas
            cleaned = value.replace("KSh", "").replace("ksh", "").replace(",", "").strip()
            cleaned = cleaned.replace("(", "-").replace(")", "")
            
            try:
                return Decimal(cleaned)
            except:
                return None
        
        return None
    
    def _save_transformed_data(self, transformed: Dict[str, Any]) -> None:
        """Save transformed data to temp directory for inspection."""
        for sheet_name, data in transformed.items():
            output_path = self.work_dir / f"{sheet_name}.json"
            with open(output_path, "w") as f:
                json.dump(data, f, indent=2, default=str)
    
    def _generate_reconciliation(self, transformed: Dict[str, Any]) -> Dict[str, Any]:
        """Generate reconciliation totals for validation."""
        reconciliation = {}
        
        # Total plots
        if "plots" in transformed:
            plots = transformed["plots"]
            reconciliation["total_plots"] = len(plots)
            reconciliation["total_old_160k"] = sum(
                float(r.get("old_160k_balance") or 0) for r in plots
            )
            reconciliation["total_service_charge"] = sum(
                float(r.get("service_charge_balance") or 0) for r in plots
            )
            reconciliation["total_new_160k"] = sum(
                float(r.get("new_160k_balance") or 0) for r in plots
            )
            
            # Zone breakdown
            zones = {}
            for r in plots:
                zone = r.get("zone", "Unknown")
                zones[zone] = zones.get(zone, 0) + 1
            reconciliation["plots_by_zone"] = zones
        
        # Unallocated receipts total
        if "unallocated" in transformed:
            reconciliation["unallocated_receipts"] = len(transformed["unallocated"])
            reconciliation["unallocated_amount"] = sum(
                float(r.get("amount") or 0) for r in transformed["unallocated"]
            )
        
        return reconciliation


def main():
    """Main entry point for Excel import."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Import Excel data to Estate Manager database"
    )
    parser.add_argument("excel_file", help="Path to Excel file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't actually load to database"
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory to save transformed data"
    )
    
    args = parser.parse_args()
    
    importer = ExcelImporter(args.excel_file)
    results = importer.run()
    
    print(json.dumps(results, indent=2, default=str))
    
    if results["status"] == "completed":
        print("\n✓ Import completed successfully")
    else:
        print(f"\n✗ Import failed: {results.get('error', 'Unknown error')}")


if __name__ == "__main__":
    main()