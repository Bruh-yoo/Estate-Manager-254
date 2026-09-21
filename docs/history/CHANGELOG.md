# Changelog

All notable changes to the Estate Manager project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed (2026-09-21 — Docker/frontend runtime remediation)
- **Frontend root route**: `/` previously rendered the default Next.js starter
  placeholder. `frontend/src/app/page.tsx` now renders `RouteRedirect` to
  `/sign-up-login-screen`; the middleware-governed auth flow is unchanged.
- **Stale frontend build output in Docker**: the compose `frontend:` service
  previously mounted `./frontend:/app` with anonymous `/app/.next` and
  `/app/node_modules` volumes. The persisted anonymous `.next` volume
  shadowed the freshly built image after rebuilds, so the container kept
  serving an old build. The service now declares no volumes and runs the
  filesystem baked into the `estate-manager-254-frontend` image
  (verified: `Mounts: []`, mapping `4028:4028`).
- **Celery beat healthcheck**: replaced the worker-oriented
  `celery_app.control.inspect().ping()` check (which caused intermittent
  10s timeouts, since beat does not answer worker pings) with a
  process-liveness check (`os.kill(1, 0)`).
- Verified that AI agents load through the `backend/app/ai/agents` shim;
  `PYTHONPATH` is intentionally left unset.

### Added
- Phase 0/1 governance and configuration artifacts
- Root configuration files (.editorconfig, CHANGELOG.md, SECURITY.md, CODE_OF_CONDUCT.md)
- Standards documentation (CODING_STANDARDS.md, API_STANDARDS.md, UI_STANDARDS.md, AI_STANDARDS.md, NAMING_CONVENTIONS.md, SECURITY_STANDARDS.md, GIT_STANDARDS.md, TESTING_STANDARDS.md, DOCUMENTATION_STANDARDS.md)
- Governance documents (PROJECT_CHARTER.md, RISK_REGISTER.md, ASSUMPTIONS_REGISTER.md, DECISION_LOG.md, GLOSSARY.md, STAKEHOLDER_MATRIX.md, PRIVACY_POLICY.md, DATA_GOVERNANCE.md, BACKUP_STRATEGY.md, DISASTER_RECOVERY.md, INCIDENT_RESPONSE.md, DEPLOYMENT_STRATEGY.md, PROJECT_ROADMAP.md, ACCEPTANCE_CRITERIA.md)
- Architecture Decision Records (ADR) for tech stack, monorepo structure, async SQLAlchemy/Alembic, JWT RBAC auth
- Additional architecture diagrams (Deployment, Infrastructure, Network, Data-Flow, Sequence, Domain Model, Business Capability Map)
- GitHub templates (PULL_REQUEST_TEMPLATE.md, ISSUE_TEMPLATE/bug_report.md, ISSUE_TEMPLATE/feature_request.md, ISSUE_TEMPLATE/config.yml)
- Security CI/CD workflow with pip-audit and bandit
- CD workflow with semantic versioning and deployment skeleton

### Phase 2 - AI Foundation & Integration
- AI circuit breaker module (`backend/app/core/circuit_breaker.py`)
- AI service configuration (`backend/app/core/ai_config.py`)
- RAG service skeleton (`ai/services/rag.py`)
- Data Quality Agent for member/property/financial data analysis
- Collections Agent for delinquency analysis and reminders
- Finance Agent for cash flow analysis and forecasting
- Audit Agent for transaction and member record auditing
- Compliance Agent for Kenya Data Protection Act and KRA compliance
- Risk Agent for payment default and security risk prediction
- Forecast Agent for cash flow, collection, and growth forecasts
- Knowledge Agent for knowledge base search and FAQ generation
- Meeting Minutes Agent for meeting transcription processing
- AI API endpoints for all agents (`/api/v1/ai/`)

### Phase 2 - Excel Import Engine
- Excel workbook parser (`excel/parser.py`) with formula extraction
- Sheet mapping engine (`excel/mapping_engine.py`) with transformations
- Excel API endpoints for validation and preview (`/api/v1/excel/`)

### Phase 2 - QuickBooks Integration
- QuickBooks OAuth2 client (`quickbooks/oauth.py`)
- GL account mapping service (`quickbooks/gl_mapping.py`)
- QuickBooks API endpoints (`/api/v1/quickbooks/`)

---

## [0.1.0] - 2026-07-19

### Added
### Phase 0 - Project Foundation
- Vision document with project mission and success metrics
- Functional requirements for core modules (Member & Property Management, Financial Management, Security Operations, Governance, Maintenance, Communications)
- Non-functional requirements (Performance, Security, Scalability, Reliability, Maintainability)
- Technology stack decisions (FastAPI, Next.js, PostgreSQL, Redis, React Native)
- Repository structure with monorepo organization
- Coding standards for Python and TypeScript
- Naming conventions for database, API, and code
- Git branching strategy and commit conventions
- Security standards (JWT auth, RBAC, data protection, audit logging)
- API standards (versioning, response format, error handling, documentation)
- UI standards (design system, components, accessibility)
- AI standards (model management, data privacy, quality assurance)

### Phase 1 - Enterprise Architecture
- C4 Context diagram showing system boundaries and external integrations
- C4 Container diagram with application containers and data stores
- C4 Component diagram for backend modules
- Design patterns documentation (Repository, Service Layer, Factory, Strategy, Observer)
- Cross-cutting concerns (Logging, Error Handling, Caching, Rate Limiting, Circuit Breaker)
- Security architecture with authentication and authorization flows
- Scalability patterns (Horizontal scaling, Database sharding, Load balancing, CDN)
- Module dependency diagram
- RBAC endpoints implementation with permission checks
- Service layer integration for all resource endpoints
- Backend-only CI/CD pipeline configuration