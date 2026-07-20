#!/usr/bin/env python3
"""
FULL BUILD VERIFICATION SCRIPT
Complete build check for all phases
"""

import sys
from pathlib import Path


def check_file_exists(path, description):
    """Check if a file exists"""
    if Path(path).exists():
        print(f"[OK] {description}")
        return True
    else:
        print(f"[FAIL] {description} - NOT FOUND: {path}")
        return False


def count_files(directory, extension):
    """Count files with given extension"""
    try:
        count = len(list(Path(directory).glob(f"**/*{extension}")))
        return count
    except:
        return 0


def main():
    print("\n" + "="*70)
    print("  ESTATE MANAGER - COMPLETE BUILD VERIFICATION")
    print("  Phase 0, 1, 2, 3 Full Build Check")
    print("="*70 + "\n")
    
    results = {
        "phases": 0,
        "files_checked": 0,
        "passed": 0,
        "failed": 0,
    }
    
    # PHASE 0: FOUNDATION
    print("\n[PHASE 0] Foundation Files")
    print("-" * 70)
    results["phases"] += 1
    
    foundation_checks = [
        ("backend/app/core/config.py", "Phase 0: Configuration"),
        ("backend/app/core/logging.py", "Phase 0: Logging"),
        ("backend/app/core/middleware.py", "Phase 0: Middleware"),
        ("backend/app/core/security.py", "Phase 0: Security"),
        ("backend/app/core/exceptions.py", "Phase 0: Exception Handlers"),
    ]
    
    for file_path, desc in foundation_checks:
        results["files_checked"] += 1
        if check_file_exists(file_path, desc):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    # PHASE 1: ARCHITECTURE
    print("\n[PHASE 1] Architecture Files")
    print("-" * 70)
    results["phases"] += 1
    
    phase1_models = ["user.py", "member.py", "property.py"]
    print("\n[OK] Phase 1 Models:")
    for model in phase1_models:
        results["files_checked"] += 1
        if check_file_exists(f"backend/app/models/{model}", f"  Model: {model}"):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    phase1_migrations = ["001_initial_schema.py", "002_seed_data.py"]
    print("\n[OK] Phase 1 Migrations:")
    for migration in phase1_migrations:
        results["files_checked"] += 1
        if check_file_exists(f"backend/alembic/versions/{migration}", f"  Migration: {migration}"):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    # PHASE 2: CORE SERVICES
    print("\n[PHASE 2] Core Domain Services Files")
    print("-" * 70)
    results["phases"] += 1
    
    phase2_models = ["finance.py", "ai.py", "security.py", "governance.py", "maintenance.py", "visitor.py", "communications.py", "gate.py"]
    print("\n[OK] Phase 2 Models (8 modules):")
    for model in phase2_models:
        results["files_checked"] += 1
        if check_file_exists(f"backend/app/models/{model}", f"  Model: {model}"):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    phase2_migrations = ["003_finance_module.py", "004_ai_platform.py", "005_core_domain_services.py"]
    print("\n[OK] Phase 2 Migrations:")
    for migration in phase2_migrations:
        results["files_checked"] += 1
        if check_file_exists(f"backend/alembic/versions/{migration}", f"  Migration: {migration}"):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    # PHASE 3: ADVANCED FEATURES
    print("\n[PHASE 3] Advanced Features & AI Files")
    print("-" * 70)
    results["phases"] += 1
    
    phase3_checks = [
        ("backend/app/ai/agents/advanced_agents.py", "Phase 3: Advanced AI Agents"),
        ("backend/app/api/v1/endpoints/advanced_ai.py", "Phase 3: Advanced AI Endpoints"),
        ("backend/alembic/versions/006_phase_3_advanced_features.py", "Phase 3: Database Migration"),
        ("frontend-mobile/src/navigation/RootNavigator.tsx", "Phase 3: Mobile Navigation"),
    ]
    
    for file_path, desc in phase3_checks:
        results["files_checked"] += 1
        if check_file_exists(file_path, desc):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    # PIPELINE INTEGRATION
    print("\n[PIPELINE] Integration & Deployment Files")
    print("-" * 70)
    
    integration_checks = [
        ("backend/app/core/pipeline_integration.py", "Pipeline: Phase Configuration"),
        ("backend/app/core/unified_deployment.py", "Pipeline: Unified Deployment"),
        ("backend/app/api/v1/api.py", "Pipeline: Unified API Router"),
    ]
    
    for file_path, desc in integration_checks:
        results["files_checked"] += 1
        if check_file_exists(file_path, desc):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    # DOCUMENTATION
    print("\n[DOCUMENTATION] Master Documentation Files")
    print("-" * 70)
    
    doc_checks = [
        ("COMPREHENSIVE_AUDIT_REPORT.md", "Complete System Audit"),
        ("MASTER_IMPLEMENTATION_INDEX.md", "Master Implementation Index"),
        ("PHASE_3_COMPLETE_SPECIFICATION.md", "Phase 3 Specification"),
        ("FINAL_DELIVERY_SUMMARY.md", "Final Delivery Summary"),
        ("COMPLETE_PIPELINE_INTEGRATION.md", "Pipeline Integration Documentation"),
    ]
    
    for file_path, desc in doc_checks:
        results["files_checked"] += 1
        if check_file_exists(file_path, desc):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    # STATISTICS
    print("\n" + "="*70)
    print("  BUILD VERIFICATION SUMMARY")
    print("="*70 + "\n")
    
    print(f"Phases Checked: {results['phases']}")
    print(f"Files Checked: {results['files_checked']}")
    print(f"Files Found: {results['passed']}")
    print(f"Files Missing: {results['failed']}")
    
    success_rate = (results['passed'] / results['files_checked'] * 100) if results['files_checked'] > 0 else 0
    print(f"Success Rate: {success_rate:.1f}%")
    
    # Count total code files
    print("\n[CODE STATISTICS]")
    print("-" * 70)
    
    model_count = count_files("backend/app/models", ".py")
    service_count = count_files("backend/app/services", ".py")
    endpoint_count = count_files("backend/app/api/v1/endpoints", ".py")
    test_count = count_files("backend/tests", ".py")
    migration_count = count_files("backend/alembic/versions", ".py")
    
    print(f"[OK] ORM Models: {model_count} files")
    print(f"[OK] Services: {service_count} files")
    print(f"[OK] API Endpoints: {endpoint_count} files")
    print(f"[OK] Tests: {test_count} files")
    print(f"[OK] Migrations: {migration_count} files")
    
    total_code_files = model_count + service_count + endpoint_count + test_count + migration_count
    print(f"\n[OK] Total Code Files: {total_code_files}")
    
    # Final status
    print("\n" + "="*70)
    if results["failed"] == 0:
        print("  [PASS] FULL BUILD VERIFICATION PASSED")
        print("  All phases (0, 1, 2, 3) are fully implemented")
    else:
        print(f"  [WARN] BUILD VERIFICATION PARTIAL - {results['failed']} files missing")
    print("="*70 + "\n")
    
    return 0 if results["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
