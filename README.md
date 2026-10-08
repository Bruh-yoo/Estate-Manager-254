# Estate Manager 254

A comprehensive enterprise-grade estate management platform for Kenyan gated communities.

## Overview

Estate Manager 254 provides complete estate management functionality including:

- **Member Portal** - Dashboard, payments, contributions, statements
- **Admin Dashboard** - User management, properties, reports
- **Finance Management** - Contributions, payments, M-Pesa integration
- **Security SOC** - Visitor management, gate control, incident reporting
- **Governance** - Board meetings, resolutions, communications
- **AI Features** - EstateGPT chatbot, document Q&A

## Architecture

```text
Browser (Next.js 16)
         │
         ▼
Frontend (Next.js 16, React 19, TypeScript, Tailwind CSS)
Port: 4028 (development), 4028 (production)
         │
         ▼
Backend (FastAPI, Python 3.11, PostgreSQL)
Port: 8000
         │
    ┌────┴────┐
    ▼         ▼
PostgreSQL   Redis
   5432      6379
```

## Technology Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Frontend | Next.js + React 19 | 16.2.10 |
| Frontend | TypeScript | 5.x |
| Frontend | Tailwind CSS | 3.4.x |
| Frontend | Framer Motion | 12.x |
| Backend | FastAPI | 0.100+ |
| Backend | Python | 3.11 |
| Database | PostgreSQL | 15 |
| Cache | Redis | 7 |
| ORM | SQLAlchemy (async) | 2.0+ |
| Auth | JWT (RS256) | - |

## Repository Structure

```text
Estate-Manager-254/
├── backend/                  # FastAPI backend
│   ├── app/                  # Application code
│   │   ├── api/v1/          # API endpoints
│   │   ├── core/            # Config, security, middleware
│   │   ├── db/              # Database models, sessions
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   └── services/        # Business logic
│   ├── alembic/versions/    # Database migrations
│   ├── tests/               # Backend tests
│   └── Dockerfile
├── frontend/                # Next.js frontend
│   ├── src/
│   │   ├── app/            # Next.js App Router pages
│   │   ├── components/     # React components
│   │   ├── lib/api/        # API client
│   │   ├── store/          # Zustand state
│   │   └── types/          # TypeScript types
│   └── Dockerfile
├── docker-compose.yml       # Development orchestration
├── docker-compose.staging.yml
├── kubernetes/              # Kubernetes manifests
├── docs/                    # Product documentation and standards
├── analytics/               # Analytics module guide
├── assets/                  # Static assets and templates
├── README.md                # This file
├── SECURITY.md              # Security policy
├── CONTRIBUTING.md          # Contribution guidelines
├── LICENSE                 # MIT license
└── .env.example            # Example environment config
```

## Quick Start (Development)

### Prerequisites

- Docker and Docker Compose
- Git
- Python 3.11 for backend work
- Node.js 20+ for frontend work

### Option 1: Docker Compose (recommended)

```powershell
# Start all services
docker compose up -d

# Verify services are running
docker compose ps

# Check health
curl http://localhost:8000/health
curl http://localhost:4028
```

### Option 2: Local backend virtual environment

```powershell
cd backend

# Create and activate virtual environment (PowerShell example)
$env:VENV_PATH = ".venv"
python -m venv $env:VENV_PATH
& $env:VENV_PATH\Scripts\Activate.ps1

# Install pinned dependencies used by CI and Docker
pip install -r requirements.lock.txt -r requirements-dev.txt

# Copy example env if needed
copy .env.example .env

# Run tests
python -m pytest tests/ -q

# Run development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --env-file .env
```

### Frontend local development

```powershell
cd frontend
npm install
npm run dev
```

### Services

| Service | Port | Description |
|---------|------|-------------|
| postgres | 5432 | PostgreSQL database |
| redis | 6379 | Redis cache |
| backend | 8000 | FastAPI backend |
| frontend | 4028 | Next.js frontend |
| minio | 9000/9001 | Object storage |

## API Documentation

- Swagger UI: http://localhost:8000/api/v1/docs
- ReDoc: http://localhost:8000/api/v1/redoc

### Key Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | Authenticate user |
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET | `/api/v1/members` | List members |
| GET | `/api/v1/properties` | List properties |
| GET | `/api/v1/contributions` | List contributions |
| GET | `/api/v1/payments` | List payments |
| GET | `/api/v1/health` | Health check |

## Authentication

The system uses JWT authentication with RS256 signing:

- **Access Token**: Short-lived (30 min), used for API requests
- **Refresh Token**: Long-lived (7 days), stored in HttpOnly cookie
- **MFA**: TOTP-based MFA supported

Tokens are set as HttpOnly cookies by the backend. The frontend does not store tokens in localStorage.

## Environment Variables

Required environment variables are documented in `.env.example`. Copy to `.env` and configure:

```bash
# Database
POSTGRES_USER=estate_admin
POSTGRES_PASSWORD=<strong-password>
POSTGRES_DB=estate_db
APP_DB_USER=estate_app
APP_DB_PASSWORD=<strong-password>
DATABASE_URL=postgresql+asyncpg://estate_app:<password>@postgres:5432/estate_db

# Redis
REDIS_URL=redis://redis:6379/0

# Security
SECRET_KEY=<32-char-secret>
JWT_SECRET_KEY=<32-char-secret>
JWT_ALGORITHM=RS256
```

## Testing

### Frontend Tests

```powershell
cd frontend
npm run type-check
npm run lint
npm run build
npm test
```

### Backend Tests

```powershell
cd backend
pytest tests/ -q
```

## Deployment

See [docs/deployment.md](docs/deployment.md) for comprehensive deployment instructions.

### Docker Production Build

```powershell
# Rebuild all images and recreate containers (recommended when code changes)
docker compose build
docker compose up -d --force-recreate

# Verify containers
docker compose ps
```

## Documentation

- [Architecture](docs/architecture.md)
- [API Reference](docs/api.md)
- [Deployment Guide](docs/deployment.md)
- [Security Policy](SECURITY.md)
- [Enterprise Specification](docs/ENTERPRISE_SPECIFICATION.md)
- [Coding Standards](docs/standards/CODING_STANDARDS.md)

## License

MIT License
