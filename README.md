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

## AI Build Prompts

This repository is designed to be built in phases using 51 AI build prompts:

| # | Module | Description |
|---|--------|-------------|
| 01 | Project Setup | Repository initialization and configuration |
| 02 | System Architecture | C4 model and design patterns |
| 03 | Database Architecture | PostgreSQL schema and migrations |
| 04 | Backend | FastAPI REST API |
| 05 | Frontend | Next.js frontend |
| 06 | Mobile | React Native/PWA |
| 07 | AI Department | AI infrastructure and agents |
| 08 | Email Agent | Email management system |
| 09 | Analytics | Analytics engine |
| 10 | Reports | Reporting engine |
| 11 | Security | Security Operations Center |
| 12 | Governance | Board management |
| 13 | Finance | Financial module |
| 14 | Maintenance | Maintenance module |
| 15 | Visitor | Visitor management |
| 16 | Excel Import | Excel import engine |
| 17 | QuickBooks Import | QuickBooks integration |
| 18 | Communications | SMS, WhatsApp, push |
| 19 | Docker | Container configuration |
| 20 | GitHub Actions | CI/CD pipeline |
| 21 | Terraform | Infrastructure as code |
| 22 | Documentation | User and technical docs |
| 23 | Chat Assistant | EstateGPT |
| 24 | RAG | Retrieval-Augmented Generation |
| 25 | Monitoring | Observability |
| 26 | Testing | Test suite |
| 27 | CCTV | Camera integration |
| 28 | Gate Control | Access control |
| 29 | Documents | Document management |
| 30 | Knowledgebase | Knowledge base |
| 31 | Notifications | Notification system |
| 32 | Workflows | Automation |
| 33 | AI Audit | Audit agent |
| 34 | AI Risk | Risk prediction |
| 35 | ETL | Data pipeline |
| 36 | Integrations | Third-party APIs |
| 37 | Member Portal | Member interface |
| 38 | Admin Portal | Administration interface |
| 39 | Board Portal | Board interface |
| 40 | Deployment | Production deployment |
| 41 | AI Data Quality | Data quality agent |
| 42 | AI Collections | Collections agent |
| 43 | AI Forecast | Forecasting agent |
| 44 | AI Compliance | Compliance agent |
| 45 | AI Maintenance | Maintenance agent |
| 46 | AI Security | Security agent |
| 47 | AI Document | Document agent |
| 48 | AI Meeting Minutes | Minutes agent |
| 49 | AI Analytics | Analytics agent |
| 50 | AI Knowledge | Knowledge agent |
| 51 | AI Estate Assistant | EstateGPT assistant |

## Phase 2 Status (2026-07-26)

### Core Services & AI Platform - ✅ 100% Complete
- **AI Agents**: All 11 specialist agents implemented and verified with corrected relative imports.
- **Finance Module**: Full GL accounting, transactions (with DELETE support), and balance management.
- **Security & Governance**: Incident tracking, gate control, and board meeting management.
- **Background Tasks**: Celery worker and beat fully configured for async processing.
- **API Integrity**: All routers integrated and validated via the Phase 0-3 pipeline.

### Infrastructure & DevOps - ✅ 100% Complete
- **Docker**: Unified orchestration with Backend, Frontend, Worker, and Beat services.
- **Repository**: Hardened with `.gitattributes` and structured dependency management.
- **Security**: CSRF protection skeleton and dedicated Email Service for secure flows.

## Technology Stack

- **Frontend**: Next.js 15, React 19, TypeScript, Tailwind CSS, shadcn/ui
- **Backend**: FastAPI, Python 3.11+, PostgreSQL, Redis, Celery
- **Mobile**: React Native, Expo, PWA
- **AI**: OpenAI API, LangChain, Vector Database
- **Infrastructure**: Docker, Kubernetes, Terraform, GitHub Actions

## Development

```bash
# Clone the repository
git clone https://github.com/your-org/estate-manager.git
cd estate-manager

# Start development environment
docker-compose up -d

# Run backend
cd backend
uvicorn app.main:app --reload

# Run frontend
cd frontend
npm run dev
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
