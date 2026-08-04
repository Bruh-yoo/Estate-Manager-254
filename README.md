# Estate Manager

A comprehensive enterprise-grade estate management platform for Kenyan gated communities, built with modern technologies and AI-powered features.

## Overview

Estate Manager is a complete monorepo solution that provides:

- **Frontend**: Next.js 15 + TypeScript + Tailwind CSS
- **Backend**: FastAPI with PostgreSQL
- **Mobile**: React Native with PWA support
- **AI**: EstateGPT and specialist AI agents
- **Security**: Security Operations Center (SOC)
- **Governance**: Complete board management system

## Architecture

```
Estate-Manager/
├── .github/           # GitHub Actions CI/CD
├── docs/              # Documentation
├── frontend/          # Next.js frontend
├── backend/           # FastAPI backend
├── mobile/            # React Native mobile app
├── database/          # PostgreSQL schema & migrations
├── docker/            # Docker configuration
├── kubernetes/        # K8s manifests
├── terraform/         # Infrastructure as code
├── scripts/           # Utility scripts
├── tests/             # Test suite
├── ai/                # AI services
├── security/          # Security module
├── analytics/         # Analytics engine
├── etl/               # ETL pipeline
├── reporting/         # Reporting engine
├── notifications/     # Notification system
├── communications/    # SMS, WhatsApp, Email
├── governance/        # Board management
├── finance/           # Financial module
├── maintenance/       # Maintenance module
├── visitor/           # Visitor management
├── gate/              # Gate control
├── cctv/              # CCTV integration
├── documents/         # Document management
├── knowledgebase/     # Knowledge base
├── integrations/      # Third-party integrations
├── quickbooks/        # QuickBooks import
├── excel/             # Excel import engine
├── emails/            # Email system
├── chat/              # Chat assistant
├── rag/               # RAG system
├── workflows/         # Workflow automation
└── monitoring/        # Monitoring & observability
```

## Current Status

### Runtime Verification - ✅ Confirmed
- **Frontend**: runs locally at `http://localhost:4028`
- **Backend**: auth and Postgres-backed runtime path validated with the real async DB lifecycle
- **Repository build verification**: the inventory and runtime verification workflow are passing with fresh evidence

### Technology Stack

- **Frontend**: Next.js 16, React 19, TypeScript, Tailwind CSS, shadcn/ui
- **Backend**: FastAPI, Python 3.11+, PostgreSQL, Redis, Celery
- **Mobile**: React Native, Expo, PWA
- **AI**: OpenAI API, LangChain, Vector Database
- **Infrastructure**: Docker, Kubernetes, Terraform, GitHub Actions

## Development

```bash
# Clone the repository
git clone https://github.com/your-org/estate-manager.git
cd estate-manager

# Frontend (verified local runtime path)
cd frontend
npm run dev

# Backend (verified local environ path)
cd ../backend
$env:SECRET_KEY="dev-secret-key-do-not-use-in-production-2024"
$env:JWT_SECRET_KEY="dev-jwt-secret-key-do-not-use-in-production-2024"
$env:DATABASE_URL="postgresql+asyncpg://estate_user:estate_password@localhost:5432/estate_db"
$env:REDIS_URL="redis://localhost:6379"
$env:ENVIRONMENT="development"
$env:DEBUG="true"
uvicorn app.main:app --reload
```

## Documentation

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
- [Phase 1 Architecture](docs/architecture/PHASE_1_ARCHITECTURE.md)
- [Additional Diagrams](docs/architecture/ADDITIONAL_DIAGRAMS.md)
- [Architecture Decision Records](docs/architecture/adr/)

## License

MIT License - See [LICENSE](LICENSE) for details.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.
