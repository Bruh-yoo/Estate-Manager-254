# Estate Manager

A comprehensive enterprise-grade estate management platform for Kenyan gated communities.

## Overview

Estate Manager is a complete monorepo solution providing:

- Frontend: Next.js 16 + TypeScript + Tailwind CSS
- Backend: FastAPI with PostgreSQL
- Mobile: React Native with PWA support
- AI: EstateGPT and specialist AI agents
- Security: Security Operations Center (SOC)
- Governance: Complete board management system

## Current Status (2026-09-22)

| Area | Status | Notes |
|------|--------|-------|
| Backend API | Verified | 186/193 tests pass (96.4%). See FINAL_RELEASE_ACCEPTANCE_REPORT.md |
| Frontend | Runnable | Verified in Docker (port 4028) and npm run dev |
| Mobile | Prototype | Expo scaffold only |
| AI agents | Security Tested | Weaviate integrated, multi-tenant security implemented |
| Test coverage | Partial | 186/193 passing. Target 95% not met |
| Security | Audited | Red-team audit done. DHI migration complete. Bandit clean |
| Kubernetes | Incomplete | Base manifests present |
| Terraform | Incomplete | VPC scaffold only |
| CI deploy job | Gated | Exits cleanly without SSH secrets |
| Celery workers | In compose | worker and beat services defined |
| Docker Hardened Images | Migrated | Backend uses dhi.io/python:3.11.16-debian13 |

## Recent Changes

### Security & Audit (2026-09-20 to 2026-09-22)
- Red-Team Static Security Audit completed (RED_TEAM_STATIC_AUDIT_REPORT.md)
- DHI Migration: Backend to dhi.io/python:3.11.16-debian13 (DHI_MIGRATION_REPORT.md)
- Weaviate Implementation: Full vector store with multi-tenant security

### AI Production Readiness (2026-08-23)
- Weaviate v4 client migration
- Production RAG path fixed (no ChromaDB in production)
- Health routes: /health/ai, /health/ai/ready

### Release Acceptance (2026-09-11)
- 186/193 tests passing (7 failures in BOLA/IDOR and RBAC)
- 125/125 security tests passing
- Verdict: CONDITIONALLY READY

## Documentation

### Security & Audit Reports
- RED_TEAM_STATIC_AUDIT_REPORT.md
- DHI_MIGRATION_REPORT.md
- WEAVIATE_IMPLEMENTATION_COMPLETE.md

### Final Reports
- docs/FINAL_AI_PRODUCTION_READINESS_REPORT.md
- docs/FINAL_RELEASE_ACCEPTANCE_REPORT.md
- docs/DOCUMENTATION_AUDIT_REPORT.md
- docs/IMPLEMENTATION_PROGRESS.md

### Core Docs
- docs/deployment.md
- docs/api.md
- docs/architecture.md

### Module READMEs
- backend/README.md
- frontend/README.md
- notifications/README.md
- quickbooks/README.md
- reporting/README.md
- security/README.md
- terraform/README.md
- tests/README.md

### Audit Artifacts
- audit_diff.txt
- backend/baseline_test_results.txt
- backend/bandit_audit.json
- backend/celerybeat-schedule
- backend/alembic/versions/008_estate_tenant_lockout.py
- backend/alembic/versions/009_pending_mfa_secret.py

## Makefile Targets

make up          # Start all services
make down        # Stop all services
make logs        # View logs
make verify      # Check service status and health
make rebuild     # Full rebuild cycle

## License

MIT License

## Contributing

See CONTRIBUTING.md
