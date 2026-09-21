# Estate Manager

A comprehensive enterprise-grade estate management platform for Kenyan gated communities, built with modern technologies and AI-powered features.

## Overview

Estate Manager is a complete monorepo solution that provides:

- **Frontend**: Next.js 16 + TypeScript + Tailwind CSS
- **Backend**: FastAPI with PostgreSQL
- **Mobile**: React Native with PWA support
- **AI**: EstateGPT and specialist AI agents
- **Security**: Security Operations Center (SOC)
- **Governance**: Complete board management system

## Repository Layout

```
Estate-Manager-254/
├── .github/           # GitHub Actions workflows and issue templates
├── ai/                # AI agents and RAG service (LangChain + Weaviate)
├── analytics/         # Analytics engine (scaffold)
├── assets/            # Static assets
├── backend/           # FastAPI backend (primary application)
├── communications/    # SMS, WhatsApp, Email modules (scaffold)
├── configs/           # Shared configuration files
├── database/          # PostgreSQL schema, migrations, seed data
├── docker/            # Additional Docker configuration notes
├── docs/              # All project documentation
├── etl/               # ETL pipeline (scaffold)
├── excel/             # Excel import engine
├── frontend/          # Next.js 16 frontend (primary application)
├── frontend-mobile/   # Mobile navigation scaffold
├── governance/        # Board management module (scaffold)
├── integrations/      # Third-party integration stubs
├── kubernetes/        # Kubernetes manifests
├── mobile/            # React Native / Expo mobile app (prototype)
├── monitoring/        # Monitoring and observability (scaffold)
├── notifications/     # Notification system (scaffold)
├── quickbooks/        # QuickBooks OAuth + GL mapping
├── reporting/         # Reporting engine (scaffold)
├── scripts/           # Setup and utility scripts
├── security/          # Security module (scaffold)
├── terraform/         # Infrastructure as code (scaffold)
├── tests/             # Top-level test suite placeholder
├── .env.example       # Environment variable reference
├── docker-compose.yml # Full local development stack
├── CONTRIBUTING.md
├── MAINTENANCE.md
└── README.md
```

## Current Status & Known Limitations

> Last updated: 2026-08-23

| Area | Status | Notes |
|------|--------|-------|
| Backend API | ⚠️ Remediation | [NOT READY FOR STAGING] See Audit Remediation Plan (2026-08-23). |
| Frontend | ✅ Runnable | Verified in Docker (`estate-manager-254-frontend`, port 4028) and via `npm run dev`. Root `/` redirects to the login screen. |
| Mobile | ⚠️ Prototype | Expo scaffold only — not production-ready. |
| AI agents | ⚠️ Skeleton | Agents and RAG service exist; vector DB (Weaviate) not wired end-to-end. |
| Test coverage | ⚠️ Partial | Auth + RBAC + governance suites pass. Full coverage target (95%) not yet met. |
| Kubernetes | ⚠️ Incomplete | Base manifests present; overlays and production config not created. |
| Terraform | ⚠️ Incomplete | VPC module scaffold only; no environment directories. |
| CI deploy job | ⚠️ Gated | Exits cleanly until SSH secrets are configured in repository settings. |
| Celery workers | ✅ In compose | `worker` and `beat` services defined in `docker-compose.yml`. |
| Flower monitoring | ❌ Not in compose | Add manually if needed. |

## Runtime Verification

> Last runtime-verified: 2026-09-21 (Docker Compose stack)

- **Frontend**: `http://localhost:4028` — verified running from the
  `estate-manager-254-frontend` production image (Next.js, `next start`).
  The root route (`/`) serves a client-side `RouteRedirect` to
  `/sign-up-login-screen` (HTTP 200); the login route also returns HTTP 200.
  The container reports no volume mounts — it runs the filesystem baked into
  the image. Verified build ID: `ocuCUVkIv9Jj19ThYqTsH`.
- **Backend**: `http://localhost:8000` — health endpoint returns 200;
  `app.main` imports successfully in the container. Auth regression suite was
  previously validated against the PostgreSQL test DB.
- **Swagger UI**: `http://localhost:8000/api/v1/docs`
- **Celery**: `worker` responds to `inspect().ping()`; `beat` is healthy using
  a process-liveness healthcheck (`os.kill(1, 0)` — see `docker-compose.yml`).
- **AI agents**: verified loading through the `backend/app/ai/agents` shim
  (which resolves the repository-root `ai/` package at runtime). `PYTHONPATH`
  is intentionally unset; do not add it.
- **Infrastructure**: PostgreSQL, Redis, Weaviate, and MinIO all verified
  running/healthy in the Compose stack.

### Technology Stack

- **Frontend**: Next.js 16, React 19, TypeScript, Tailwind CSS, shadcn/ui
- **Backend**: FastAPI, Python 3.11+, PostgreSQL, Redis, Celery
- **Mobile**: React Native, Expo, PWA
- **AI**: OpenAI API, LangChain, Vector Database
- **Infrastructure**: Docker, Kubernetes, Terraform, GitHub Actions

## Prerequisites

- Node.js 20+
- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (for containerised setup)

## Quick Start (Docker)

```bash
git clone https://github.com/Bruh-yoo/Estate-Manager-254.git
cd Estate-Manager-254
cp .env.example .env          # fill in secrets
docker-compose up -d
docker-compose exec backend alembic upgrade head
# Frontend: http://localhost:4028
# Backend API: http://localhost:8000
# Swagger UI: http://localhost:8000/api/v1/docs
```

## Development (local, no Docker)

```bash
git clone https://github.com/Bruh-yoo/Estate-Manager-254.git
cd Estate-Manager-254

# Frontend
cd frontend
npm install
npm run dev          # http://localhost:4028

# Backend — install via pip (matches CI and Docker)
cd ../backend
pip install -r requirements.lock.txt -r requirements-dev.txt

# Set required env vars (PowerShell)
$env:SECRET_KEY="dev-secret-key-do-not-use-in-production-2024"
$env:JWT_SECRET_KEY="dev-jwt-secret-key-do-not-use-in-production-2024"
$env:DATABASE_URL="postgresql+asyncpg://estate_user:estate_password@localhost:5432/estate_db"
$env:REDIS_URL="redis://localhost:6379"
$env:ENVIRONMENT="development"
$env:DEBUG="true"
uvicorn app.main:app --reload   # http://localhost:8000
```

## Running Tests

```bash
# Backend — requires a running PostgreSQL test database
cd backend
$env:DATABASE_URL="postgresql+asyncpg://test_user:test_password@localhost:5432/test_estate_db"
pip install -r requirements.lock.txt -r requirements-dev.txt
python -m pytest tests/ -q
pytest --cov=app --cov-report=html   # HTML coverage report

# Frontend
cd frontend
npm test
npm run type-check

# All (via helper script — Linux/macOS)
bash verify-tests.sh
```

### Documentation
- [Deployment Guide](docs/deployment.md)
- [API Reference](docs/api.md)
- [Architecture Overview](docs/architecture.md)

### Governance Documents
- [Project Charter](docs/governance/PROJECT_CHARTER.md)
- [Risk Register](docs/governance/RISK_REGISTER.md)
- [Privacy Policy](docs/governance/PRIVACY_POLICY.md)
- [Data Governance](docs/governance/DATA_GOVERNANCE.md)

### Standards
- [Coding Standards](docs/standards/CODING_STANDARDS.md)
- [API Standards](docs/standards/API_STANDARDS.md)
- [Security Standards](docs/standards/SECURITY_STANDARDS.md)
- [Testing Standards](docs/standards/TESTING_STANDARDS.md)

### Architecture
- [Phase 1 Architecture](docs/architecture.md)
- [Additional Diagrams](docs/architecture/ADDITIONAL_DIAGRAMS.md)
- [Architecture Decision Records](docs/architecture/adr/)

## License

MIT License - See [LICENSE](LICENSE) for details.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

## Maintenance

See [MAINTENANCE.md](MAINTENANCE.md) for routine operational runbooks (migrations, backups, scaling, rollback, dependency updates).
