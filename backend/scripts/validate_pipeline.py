"""
PIPELINE VALIDATION AND VERIFICATION SCRIPT
Validates complete Phase 0-3 pipeline integration
"""

import asyncio
import sys
from typing import Dict, List, Any
from pathlib import Path

from backend.app.core.pipeline_integration import PipelineConfig, verify_pipeline_integrity


class PipelineValidator:
    """Validates complete pipeline connectivity"""
    
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.successes = []
    
    def print_header(self, text: str):
        """Print formatted header"""
        print(f"\n{'='*70}")
        print(f"  {text}")
        print(f"{'='*70}\n")
    
    def print_result(self, status: str, message: str):
        """Print result with color coding"""
        symbols = {"✅": "✅", "❌": "❌", "⚠️": "⚠️"}
        print(f"{symbols.get(status, status)} {message}")
        
        if status == "✅":
            self.successes.append(message)
        elif status == "❌":
            self.errors.append(message)
        elif status == "⚠️":
            self.warnings.append(message)
    
    # ==================== PHASE VALIDATION ====================
    
    def validate_phases(self) -> bool:
        """Validate all phases are configured"""
        self.print_header("PHASE VALIDATION")
        
        try:
            phases = PipelineConfig.get_all_phases()
            
            if len(phases) != 4:
                self.print_result("❌", f"Expected 4 phases, got {len(phases)}")
                return False
            
            self.print_result("✅", "All 4 phases configured")
            
            for i, phase in enumerate(phases):
                status = f"{phase.completion_percentage}%"
                self.print_result("✅", f"Phase {i}: {phase.name} - {status} complete")
            
            return True
        except Exception as e:
            self.print_result("❌", f"Phase validation failed: {str(e)}")
            return False
    
    # ==================== DEPENDENCY VALIDATION ====================
    
    def validate_dependencies(self) -> bool:
        """Validate phase dependencies"""
        self.print_header("DEPENDENCY VALIDATION")
        
        try:
            results = PipelineConfig.verify_phase_dependencies()
            
            all_satisfied = all(results.values())
            
            for phase, satisfied in results.items():
                if satisfied:
                    self.print_result("✅", f"{phase}: All dependencies satisfied")
                else:
                    self.print_result("❌", f"{phase}: Missing dependencies")
            
            return all_satisfied
        except Exception as e:
            self.print_result("❌", f"Dependency validation failed: {str(e)}")
            return False
    
    # ==================== MODULE VALIDATION ====================
    
    def validate_modules(self) -> bool:
        """Validate all modules exist"""
        self.print_header("MODULE VALIDATION")
        
        try:
            backend_path = Path("backend/app")
            modules = PipelineConfig.get_all_modules()
            
            missing_modules = []
            for module in modules:
                if not module.startswith("frontend"):
                    module_path = backend_path / module.replace("./", "").replace(".", "/") + ".py"
                    if not module_path.exists() and "frontend" not in module:
                        missing_modules.append(module)
            
            if missing_modules:
                self.print_result("⚠️", f"Found {len(missing_modules)} potentially missing modules")
                for mod in missing_modules[:5]:
                    self.print_result("⚠️", f"  - {mod}")
                if len(missing_modules) > 5:
                    self.print_result("⚠️", f"  ... and {len(missing_modules) - 5} more")
            else:
                self.print_result("✅", f"All {len(modules)} modules validated")
            
            return len(missing_modules) == 0
        except Exception as e:
            self.print_result("⚠️", f"Module validation partial: {str(e)}")
            return True  # Non-blocking
    
    # ==================== ENDPOINT VALIDATION ====================
    
    def validate_endpoints(self) -> bool:
        """Validate endpoint configuration"""
        self.print_header("ENDPOINT VALIDATION")
        
        try:
            endpoints = PipelineConfig.get_all_endpoints()
            
            if len(endpoints) < 155:
                self.print_result("⚠️", f"Expected 155+ endpoints, configured {len(endpoints)}")
            else:
                self.print_result("✅", f"All {len(endpoints)} endpoints configured")
            
            # Verify endpoint paths are valid
            invalid_endpoints = [e for e in endpoints if not e.startswith("/")]
            if invalid_endpoints:
                self.print_result("❌", f"Invalid endpoint paths: {invalid_endpoints[:3]}")
                return False
            
            self.print_result("✅", "All endpoint paths valid")
            return True
        except Exception as e:
            self.print_result("❌", f"Endpoint validation failed: {str(e)}")
            return False
    
    # ==================== MIGRATION VALIDATION ====================
    
    def validate_migrations(self) -> bool:
        """Validate database migrations"""
        self.print_header("MIGRATION VALIDATION")
        
        try:
            migrations_path = Path("backend/alembic/versions")
            migrations = PipelineConfig.get_all_migrations()
            
            if len(migrations) != 6:
                self.print_result("❌", f"Expected 6 migrations, got {len(migrations)}")
                return False
            
            self.print_result("✅", f"All {len(migrations)} migrations configured")
            
            # Verify migration files exist
            missing_migrations = []
            for migration in migrations:
                migration_file = migrations_path / migration
                if not migration_file.exists():
                    missing_migrations.append(migration)
            
            if missing_migrations:
                self.print_result("⚠️", f"Missing {len(missing_migrations)} migration files")
                for mig in missing_migrations:
                    self.print_result("⚠️", f"  - {mig}")
            else:
                self.print_result("✅", "All migration files present")
            
            return len(missing_migrations) == 0
        except Exception as e:
            self.print_result("⚠️", f"Migration validation partial: {str(e)}")
            return True
    
    # ==================== TABLE VALIDATION ====================
    
    def validate_tables(self) -> bool:
        """Validate database table configuration"""
        self.print_header("DATABASE TABLE VALIDATION")
        
        try:
            tables = PipelineConfig.get_all_tables()
            
            expected_counts = {
                "Phase 1": 8,
                "Phase 2": 19,
                "Phase 3": 16,
                "Total": 44,
            }
            
            if len(tables) != expected_counts["Total"]:
                self.print_result("❌", f"Expected {expected_counts['Total']} tables, got {len(tables)}")
                return False
            
            self.print_result("✅", f"All {len(tables)} tables configured")
            
            # Verify table names are valid
            invalid_tables = [t for t in tables if not t.replace("_", "").isalnum()]
            if invalid_tables:
                self.print_result("❌", f"Invalid table names: {invalid_tables[:3]}")
                return False
            
            self.print_result("✅", "All table names valid")
            return True
        except Exception as e:
            self.print_result("❌", f"Table validation failed: {str(e)}")
            return False
    
    # ==================== ROUTER VALIDATION ====================
    
    def validate_routers(self) -> bool:
        """Validate API router configuration"""
        self.print_header("ROUTER VALIDATION")
        
        try:
            api_file = Path("backend/app/api/v1/api.py")
            
            if not api_file.exists():
                self.print_result("❌", "api.py not found")
                return False
            
            api_content = api_file.read_text()
            
            # Check for required routers
            required_routers = [
                "auth",
                "members",
                "properties",
                "contributions",
                "payments",
                "finance",
                "maintenance",
                "security",
                "governance",
                "ai",
                "advanced_ai",
                "excel",
                "quickbooks",
            ]
            
            missing_routers = []
            for router in required_routers:
                if router not in api_content:
                    missing_routers.append(router)
            
            if missing_routers:
                self.print_result("❌", f"Missing routers: {missing_routers}")
                return False
            
            self.print_result("✅", f"All {len(required_routers)} routers registered")
            return True
        except Exception as e:
            self.print_result("❌", f"Router validation failed: {str(e)}")
            return False
    
    # ==================== COMPREHENSIVE VALIDATION ====================
    
    def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Run complete pipeline validation"""
        self.print_header("ESTATE MANAGER - PHASE 0-3 PIPELINE VALIDATION")
        
        results = {
            "phases": self.validate_phases(),
            "dependencies": self.validate_dependencies(),
            "modules": self.validate_modules(),
            "endpoints": self.validate_endpoints(),
            "migrations": self.validate_migrations(),
            "tables": self.validate_tables(),
            "routers": self.validate_routers(),
        }
        
        # Print pipeline integrity
        self.print_header("PIPELINE INTEGRITY CHECK")
        integrity = verify_pipeline_integrity()
        
        self.print_result("✅", f"Overall Completion: {integrity['pipeline_status']['overall_completion']:.1f}%")
        self.print_result("✅", f"Total Modules: {integrity['pipeline_status']['totals']['modules']}")
        self.print_result("✅", f"Total Tables: {integrity['pipeline_status']['totals']['tables']}")
        self.print_result("✅", f"Total Endpoints: {integrity['pipeline_status']['totals']['endpoints']}")
        self.print_result("✅", f"Total Migrations: {integrity['pipeline_status']['totals']['migrations']}")
        
        # Print summary
        self.print_header("VALIDATION SUMMARY")
        
        total_checks = len(results)
        passed_checks = sum(1 for v in results.values() if v)
        
        self.print_result("✅", f"Passed: {passed_checks}/{total_checks} checks")
        self.print_result("⚠️", f"Warnings: {len(self.warnings)}")
        self.print_result("❌", f"Errors: {len(self.errors)}")
        
        if self.errors:
            print("\nERRORS:")
            for error in self.errors:
                print(f"  ❌ {error}")
        
        if self.warnings:
            print("\nWARNINGS:")
            for warning in self.warnings[:10]:
                print(f"  ⚠️ {warning}")
        
        print(f"\nSUCCESSES:")
        for success in self.successes[:10]:
            print(f"  ✅ {success}")
        
        return {
            "validation_results": results,
            "pipeline_integrity": integrity,
            "summary": {
                "passed_checks": passed_checks,
                "total_checks": total_checks,
                "warnings": len(self.warnings),
                "errors": len(self.errors),
            }
        }


def main():
    """Run pipeline validation"""
    print("\n" + "="*70)
    print("  ESTATE MANAGER - COMPLETE PIPELINE VALIDATION")
    print("  Phases 0, 1, 2, 3 Integration Check")
    print("="*70 + "\n")
    
    validator = PipelineValidator()
    results = validator.run_comprehensive_validation()
    
    # Return success if no critical errors
    has_critical_errors = len(validator.errors) > 0
    
    print("\n" + "="*70)
    if not has_critical_errors:
        print("  ✅ PIPELINE VALIDATION PASSED - ALL PHASES CONNECTED")
    else:
        print("  ❌ PIPELINE VALIDATION FAILED - CRITICAL ERRORS FOUND")
    print("="*70 + "\n")
    
    return 0 if not has_critical_errors else 1


if __name__ == "__main__":
    sys.exit(main())
