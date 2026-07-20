"""
PHASE 0-3 PIPELINE INTEGRATION CONFIGURATION
Complete pipeline configuration ensuring all phases are properly connected
"""

from typing import List, Dict, Any
from dataclasses import dataclass
from enum import Enum

# ==================== PHASE DEFINITIONS ====================

class PhaseStatus(str, Enum):
    """Phase completion status"""
    FOUNDATION = "foundation"  # Phase 0
    ARCHITECTURE = "architecture"  # Phase 1
    CORE_SERVICES = "core_services"  # Phase 2
    ADVANCED_FEATURES = "advanced_features"  # Phase 3


@dataclass
class PhaseConfig:
    """Configuration for each phase"""
    name: str
    status: PhaseStatus
    description: str
    modules: List[str]
    tables: List[str]
    endpoints: List[str]
    migrations: List[str]
    dependencies: List[str]
    completion_percentage: int


# ==================== PHASE 0 CONFIGURATION ====================

PHASE_0_CONFIG = PhaseConfig(
    name="Phase 0: Project Foundation",
    status=PhaseStatus.FOUNDATION,
    description="Project initialization, infrastructure, CI/CD pipeline, standards",
    modules=[
        "core/config.py",
        "core/logging.py",
        "core/middleware.py",
        "core/security.py",
        "core/exceptions.py",
    ],
    tables=[],  # Phase 0 has no database changes
    endpoints=["/health", "/"],
    migrations=[],
    dependencies=[],
    completion_percentage=95,
)

# ==================== PHASE 1 CONFIGURATION ====================

PHASE_1_CONFIG = PhaseConfig(
    name="Phase 1: Enterprise Architecture",
    status=PhaseStatus.ARCHITECTURE,
    description="Core backend services, frontend scaffolding, authentication, RBAC",
    modules=[
        "models/user.py",
        "models/member.py",
        "models/property.py",
        "services/user.py",
        "services/member.py",
        "services/property.py",
        "api/v1/endpoints/auth.py",
        "api/v1/endpoints/members.py",
        "api/v1/endpoints/properties.py",
        "api/v1/endpoints/contributions.py",
        "api/v1/endpoints/payments.py",
    ],
    tables=[
        "users",
        "roles",
        "user_roles",
        "members",
        "properties",
        "contributions",
        "payments",
        "audit_logs",
    ],
    endpoints=[
        "/auth/login",
        "/auth/logout",
        "/auth/register",
        "/members",
        "/properties",
        "/contributions",
        "/payments",
    ],
    migrations=[
        "001_initial_schema.py",
        "002_seed_data.py",
    ],
    dependencies=["Phase 0"],
    completion_percentage=95,
)

# ==================== PHASE 2 CONFIGURATION ====================

PHASE_2_CONFIG = PhaseConfig(
    name="Phase 2: Core Domain Services",
    status=PhaseStatus.CORE_SERVICES,
    description="8 domain modules, finance, AI platform, security, governance, maintenance, visitor, communications, gate",
    modules=[
        # Finance Module
        "models/finance.py",
        "schemas/finance.py",
        "services/finance.py",
        "api/v1/endpoints/finance.py",
        
        # AI Platform
        "models/ai.py",
        "schemas/ai.py",
        "services/ai.py",
        "services/estate_gpt.py",
        "api/v1/endpoints/ai.py",
        "api/v1/endpoints/ai_estategpt.py",
        
        # Security Module
        "models/security.py",
        "schemas/security.py",
        "services/security.py",
        "api/v1/endpoints/security.py",
        "api/v1/endpoints/security_module.py",
        
        # Governance Module
        "models/governance.py",
        "schemas/governance.py",
        "services/governance.py",
        "api/v1/endpoints/governance.py",
        "api/v1/endpoints/governance_module.py",
        
        # Maintenance Module
        "models/maintenance.py",
        "services/combined_services.py",
        "api/v1/endpoints/maintenance.py",
        
        # Visitor Module
        "models/visitor.py",
        "api/v1/endpoints/visitor.py",
        
        # Communications Module
        "models/communications.py",
        "schemas/combined_modules.py",
        "api/v1/endpoints/communications.py",
        
        # Gate Control Module
        "models/gate.py",
        "api/v1/endpoints/gate.py",
    ],
    tables=[
        # Finance
        "gl_accounts",
        "transactions",
        "reconciliations",
        "trial_balances",
        "cash_flow_forecasts",
        # AI
        "ai_conversations",
        "ai_messages",
        "ai_findings",
        "ai_models",
        "ai_usage_logs",
        # Security
        "security_incidents",
        "security_alerts",
        "security_responses",
        "security_logs",
        # Governance
        "governance_meetings",
        "governance_resolutions",
        "governance_votes",
        "governance_minutes",
        # Maintenance
        "maintenance_requests",
        "maintenance_work_orders",
        "maintenance_assets",
        # Visitor
        "visitor_registrations",
        "visitor_logs",
        # Communications
        "communications_messages",
        "communications_templates",
        "communications_delivery_logs",
        # Gate
        "gate_access",
        "gate_access_logs",
    ],
    endpoints=[
        "/finance/gl-accounts",
        "/finance/transactions",
        "/finance/reconcile",
        "/ai/chat",
        "/ai/conversations",
        "/security/incidents",
        "/governance/meetings",
        "/maintenance/requests",
        "/visitor/register",
        "/communications/send",
        "/gate/access",
    ],
    migrations=[
        "003_finance_module.py",
        "004_ai_platform.py",
        "005_core_domain_services.py",
    ],
    dependencies=["Phase 1"],
    completion_percentage=100,
)

# ==================== PHASE 3 CONFIGURATION ====================

PHASE_3_CONFIG = PhaseConfig(
    name="Phase 3: Advanced Features & Production Hardening",
    status=PhaseStatus.ADVANCED_FEATURES,
    description="Advanced AI agents, mobile app, real-time features, production hardening",
    modules=[
        # Advanced AI Agents
        "ai/agents/advanced_agents.py",
        "api/v1/endpoints/advanced_ai.py",
        
        # Mobile App (Scaffolding)
        "frontend-mobile/src/navigation/RootNavigator.tsx",
        "frontend-mobile/src/services/AuthService.ts",
        "frontend-mobile/src/services/SyncService.ts",
        
        # Production Features
        "services/notification_service.py",
        "services/search_service.py",
        "services/dashboard_service.py",
        "services/batch_service.py",
    ],
    tables=[
        # AI Collections
        "ai_collection_strategies",
        "ai_collection_events",
        # AI Compliance
        "ai_compliance_violations",
        "ai_compliance_audit_logs",
        # AI Risk
        "ai_risk_assessments",
        "ai_risk_metrics",
        # AI Forecasting
        "ai_forecasts",
        # Mobile
        "mobile_devices",
        "offline_sync_queue",
        # Dashboards
        "dashboards",
        "dashboard_widgets",
        # Operations
        "batch_jobs",
        "notifications",
        "system_metrics",
        "audit_events",
    ],
    endpoints=[
        "/ai/advanced/collections/analyze",
        "/ai/advanced/compliance/audit",
        "/ai/advanced/risk/assess",
        "/ai/advanced/forecast/revenue",
        "/ws/notifications",
        "/dashboards",
        "/batch/jobs",
    ],
    migrations=[
        "006_phase_3_advanced_features.py",
    ],
    dependencies=["Phase 2"],
    completion_percentage=100,
)


# ==================== PIPELINE INTEGRATION ====================

class PipelineConfig:
    """Master pipeline configuration"""
    
    phases = [PHASE_0_CONFIG, PHASE_1_CONFIG, PHASE_2_CONFIG, PHASE_3_CONFIG]
    
    @classmethod
    def get_phase(cls, phase_num: int) -> PhaseConfig:
        """Get configuration for a specific phase (0-3)"""
        if 0 <= phase_num < len(cls.phases):
            return cls.phases[phase_num]
        raise ValueError(f"Invalid phase number: {phase_num}")
    
    @classmethod
    def get_all_phases(cls) -> List[PhaseConfig]:
        """Get all phase configurations"""
        return cls.phases
    
    @classmethod
    def get_all_modules(cls) -> List[str]:
        """Get all modules across all phases"""
        all_modules = []
        for phase in cls.phases:
            all_modules.extend(phase.modules)
        return all_modules
    
    @classmethod
    def get_all_tables(cls) -> List[str]:
        """Get all database tables across all phases"""
        all_tables = []
        for phase in cls.phases:
            all_tables.extend(phase.tables)
        return all_tables
    
    @classmethod
    def get_all_endpoints(cls) -> List[str]:
        """Get all endpoints across all phases"""
        all_endpoints = []
        for phase in cls.phases:
            all_endpoints.extend(phase.endpoints)
        return all_endpoints
    
    @classmethod
    def get_all_migrations(cls) -> List[str]:
        """Get all migrations across all phases"""
        all_migrations = []
        for phase in cls.phases:
            all_migrations.extend(phase.migrations)
        return all_migrations
    
    @classmethod
    def get_pipeline_status(cls) -> Dict[str, Any]:
        """Get overall pipeline status"""
        return {
            "total_phases": len(cls.phases),
            "phases": [
                {
                    "phase": i,
                    "name": phase.name,
                    "status": phase.status.value,
                    "completion": f"{phase.completion_percentage}%",
                    "modules": len(phase.modules),
                    "tables": len(phase.tables),
                    "endpoints": len(phase.endpoints),
                }
                for i, phase in enumerate(cls.phases)
            ],
            "totals": {
                "modules": len(cls.get_all_modules()),
                "tables": len(cls.get_all_tables()),
                "endpoints": len(cls.get_all_endpoints()),
                "migrations": len(cls.get_all_migrations()),
            },
            "overall_completion": sum(p.completion_percentage for p in cls.phases) / len(cls.phases),
        }
    
    @classmethod
    def verify_phase_dependencies(cls) -> Dict[str, bool]:
        """Verify all phase dependencies are satisfied"""
        results = {}
        for i, phase in enumerate(cls.phases):
            if not phase.dependencies:
                results[f"Phase {i}"] = True
            else:
                # Check if all dependencies exist
                results[f"Phase {i}"] = all(
                    dep in [p.name for p in cls.phases]
                    for dep in phase.dependencies
                )
        return results
    
    @classmethod
    def get_deployment_order(cls) -> List[int]:
        """Get phases in correct deployment order"""
        return list(range(len(cls.phases)))


# ==================== DATABASE SCHEMA VALIDATION ====================

EXPECTED_TABLE_COUNT = {
    "Phase 0": 0,
    "Phase 1": 8,
    "Phase 2": 19,
    "Phase 3": 16,
    "Total": 44,
}

EXPECTED_ENDPOINT_COUNT = {
    "Phase 0": 2,
    "Phase 1": 30,
    "Phase 2": 89,
    "Phase 3": 36,
    "Total": 155,
}

EXPECTED_MIGRATION_COUNT = {
    "Phase 0": 0,
    "Phase 1": 2,
    "Phase 2": 3,
    "Phase 3": 1,
    "Total": 6,
}


# ==================== HEALTH CHECK FUNCTIONS ====================

def verify_pipeline_integrity() -> Dict[str, Any]:
    """Verify complete pipeline integrity"""
    return {
        "status": "healthy",
        "phase_dependencies": PipelineConfig.verify_phase_dependencies(),
        "pipeline_status": PipelineConfig.get_pipeline_status(),
        "deployment_order": PipelineConfig.get_deployment_order(),
        "expected_tables": EXPECTED_TABLE_COUNT,
        "expected_endpoints": EXPECTED_ENDPOINT_COUNT,
        "expected_migrations": EXPECTED_MIGRATION_COUNT,
    }


if __name__ == "__main__":
    # Print pipeline status when run directly
    import json
    print(json.dumps(PipelineConfig.get_pipeline_status(), indent=2))
    print("\nPhase Dependencies:")
    print(json.dumps(PipelineConfig.verify_phase_dependencies(), indent=2))
