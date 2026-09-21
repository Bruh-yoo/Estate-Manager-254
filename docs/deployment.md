# Deployment Guide

## Release Notes (2026-08-23)

### Audit Remediation (Urgent)
- **Verdict**: [NOT READY FOR STAGING] pending remediation verification.
- **Liveness/Readiness**: `/ready` endpoint implemented for dependency health monitoring.
- **CI Security**: Bandit, pip-audit, Trivy, and Gitleaks integrated as gating checks.
- **DB Security**: Multi-role structure (admin vs app) implemented; TLS enforced in connection strings.
- **Resource Limits**: Bounds applied to all containerized services.

### Current Environment Mapping
| Service | Verified Local Target | Notes |
|---------|----------------------|-------|
| Frontend | `http://localhost:4028` | Verified in Docker: `estate-manager-254-frontend` image, `next start`, Compose mapping `4028:4028`, no container volume mounts. Root `/` serves a client-side redirect to `/sign-up-login-screen`. Also verified via `npm run dev`. |
| Backend | `http://localhost:8000` | API runtime path is defined via FastAPI; health endpoint verified 200 in the Compose stack. |
| Database | local PostgreSQL service | Auth suite validated against the Postgres test DB |
| Redis | `redis://localhost:6379` | Required for backend runtime context |

## Overview

Estate Manager is deployed using Docker containers orchestrated with Docker Compose for development and Kubernetes for production. The deployment follows best practices for:

- Container security (non-root users)
- Environment-based configuration
- Health monitoring
- Automated backups
- Horizontal scaling

## Development Deployment

### Prerequisites

- Docker and Docker Compose
- Node.js 20+
- Python 3.11+
- Git

### Quick Start

```bash
# Clone the repository
git clone https://github.com/Bruh-yoo/Estate-Manager-254.git
cd Estate-Manager-254

# Create environment file
cp .env.example .env

# Start all services
docker-compose up -d

# Run database migrations
docker-compose exec backend alembic upgrade head

# Access the services
# Backend API:   http://localhost:8000
# Swagger UI:    http://localhost:8000/api/v1/docs
# Frontend:      http://localhost:4028
# MinIO Console: http://localhost:9001
```

### Services

| Service | Port | Description |
|---------|------|-------------|
| postgres | 5432 | PostgreSQL database |
| redis | 6379 | Redis cache and queue |
| backend | 8000 | FastAPI backend |
| frontend | 4028 | Next.js frontend |
| worker | - | Celery background worker |
| beat | - | Celery beat scheduler |
| flower | 5555 | Celery monitoring (not in compose — add manually if needed) |
| minio | 9000/9001 | Object storage |

### Environment Variables

Create a `.env` file with the following variables:

```bash
# Database — Primary Admin
POSTGRES_USER=estate_admin
POSTGRES_PASSWORD=your-strong-password
POSTGRES_DB=estate_db

# Database — Application Role (Least Privilege)
APP_DB_USER=estate_app
APP_DB_PASSWORD=your-app-password
DATABASE_URL=postgresql+asyncpg://estate_app:your-app-password@postgres:5432/estate_db?ssl=require

# Redis
REDIS_URL=redis://redis:6379/0

# Security (Min 32 chars, RS256 enforced)
SECRET_KEY=your-32-char-secret-key-here
JWT_SECRET_KEY=your-32-char-jwt-secret-here
JWT_ALGORITHM=RS256

# M-PESA
MPESA_CONSUMER_KEY=your-consumer-key
MPESA_CONSUMER_SECRET=your-consumer-secret
MPESA_BUSINESS_SHORTCODE=your-shortcode
MPESA_PASSKEY=your-passkey
MPESA_CALLBACK_URL=https://api.estatemanager.co.ke/api/v1/webhooks/mpesa

# OpenAI
OPENAI_API_KEY=your-openai-api-key

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# Twilio
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=+1234567890
```

---

## Production Deployment

### Kubernetes

```bash
# Deploy to Kubernetes
kubectl apply -f kubernetes/

# Check deployment status
kubectl get pods -n estate-manager

# View logs
kubectl logs -f deployment/backend -n estate-manager
```

### Environment Variables

Required environment variables for production:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:password@postgres:5432/estate_db

# Security
SECRET_KEY=<your-secret-key>
JWT_SECRET_KEY=<your-jwt-secret>

# External Services
MPESA_CONSUMER_KEY=<your-key>
MPESA_CONSUMER_SECRET=<your-secret>
TWILIO_ACCOUNT_SID=<your-sid>
TWILIO_AUTH_TOKEN=<your-token>
OPENAI_API_KEY=<your-key>
```

### Secrets Management

Use Kubernetes secrets for sensitive values:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: estate-secrets
type: Opaque
data:
  secret-key: <base64-encoded>
  jwt-secret: <base64-encoded>
  mpesa-key: <base64-encoded>
  mpesa-secret: <base64-encoded>
```

---

## CI/CD Pipeline

The repository keeps test automation in [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) and deployment automation in [`.github/workflows/cd.yml`](../.github/workflows/cd.yml). Each workflow file is the single source of truth for its jobs — do not duplicate the workflow logic here.

### Pipeline Jobs (summary)

| Job | Workflow | Trigger | What it does |
|-----|----------|---------|-------------|
| `backend-test` | `ci.yml` | push/PR | Runs flake8, mypy, pytest with coverage gate (80% minimum); uploads to Codecov |
| `frontend-test` | `ci.yml` | push/PR | `npm ci`, ESLint, Jest |
| `build-and-push` | `cd.yml` | push to `master` | Builds Docker images with digest tracking |
| `deploy` | `cd.yml` | push to `master` | Runs the gated deployment steps, including security scans and health-gated promotion/rollback |

> Note: the repository default branch is `master`, and the current `cd.yml` workflow is configured to trigger on `master`. Historical docs that reference `main` are stale; this is a clear `main`-vs-`master` mismatch to keep in mind during rollout.

---

## Monitoring

### Health Check Endpoints

**Liveness Check**
```
GET /health
```
Response:
```json
{
  "status": "healthy"
}
```

**Readiness Check (Postgres + Redis)**
```
GET /ready
```
Response:
```json
{
  "status": "ready",
  "checks": {
    "postgres": "ok",
    "redis": "ok"
  },
  "version": "1.0.0"
}
```

### Logs

Logs are output in JSON format for easy parsing:

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "info",
  "logger": "app.main",
  "message": "request_completed",
  "method": "GET",
  "path": "/api/v1/members",
  "status_code": 200,
  "duration_ms": 45.23
}
```

---

## Backup and Recovery

### Database Backup

```bash
# Create backup
docker exec estate-postgres pg_dump -U estate_admin estate_db > backup.sql

# Restore backup
docker exec -i estate-postgres psql -U estate_admin estate_db < backup.sql
```

### Automated Backups

Configure cron job for daily backups:

```bash
# Daily backup at 2 AM
0 2 * * * docker exec estate-postgres pg_dump -U estate_admin estate_db > /backups/estate_$(date +%Y%m%d).sql
```

### File Storage

MinIO provides S3-compatible storage for documents. Configure lifecycle policies:

```json
{
  "Rules": [
    {
      "ID": "cleanup-old-files",
      "Status": "Enabled",
      "Expiration": {
        "Days": 365
      }
    }
  ]
}
```

---

## Scaling

### Horizontal Scaling

```bash
# Scale backend services
docker-compose up -d --scale backend=3

# Scale Celery workers
docker-compose up -d --scale worker=2
```

### Database

- Use read replicas for reporting
- Enable connection pooling
- Configure appropriate indexes

### Cache

- Redis cluster for high availability
- Configure TTL for cache entries
- Monitor memory usage

---

## Security Considerations

### Container Security

- All services run as non-root users
- Read-only root filesystem where possible
- Security scanning in CI/CD pipeline
- Regular base image updates

### Network Security

- TLS termination at load balancer
- Internal network for service communication
- Firewall rules for database access
- VPN for admin access

### Data Security

- Encryption at rest for database
- Encryption in transit (TLS 1.3)
- Regular security audits
- Penetration testing

---

## Troubleshooting

### Common Issues

1. **Database connection failed**
   - Check DATABASE_URL environment variable
   - Verify PostgreSQL is running
   - Check network connectivity

2. **Redis connection failed**
   - Check REDIS_URL environment variable
   - Verify Redis is running
   - Check connection pool settings

3. **M-PESA integration not working**
   - Verify M-PESA credentials
   - Check callback URL is accessible
   - Review M-PESA sandbox vs production

4. **Frontend serves stale content after a rebuild**
   - Symptom: `docker compose build frontend` succeeds, but the container
     keeps serving the old build (e.g. the old starter page instead of the
     current app).
   - Cause (historical): the compose file previously declared a `/app/.next`
     anonymous volume. Docker persists anonymous volumes across recreations,
     so the stale build output shadowed the freshly built image.
   - Resolution: the `frontend:` service now declares **no volumes** — it runs
     the filesystem baked into the image. Verify with:
     ```powershell
     docker inspect estate-frontend --format '{{json .Mounts}}'   # expect []
     docker exec estate-frontend cat /app/.next/BUILD_ID           # current build
     ```
   - Correct rebuild flow:
     ```powershell
     docker compose build frontend
     docker compose up -d --force-recreate frontend
     ```

5. **Celery beat reported unhealthy**
   - The beat scheduler does not answer `celery control inspect` pings
     (those target workers) and listens on no port. Its healthcheck is
     therefore a process-liveness check (`python -c "import os; os.kill(1, 0)"`).
   - If beat is unhealthy, check `docker compose logs beat` for scheduler
     errors rather than broker connectivity.

### Logs

```bash
# View backend logs
docker-compose logs -f backend

# View database logs
docker-compose logs -f postgres

# View all logs
docker-compose logs -f
```

### Health Checks

```bash
# Check backend health
curl http://localhost:8000/health

# Check database connection
docker-compose exec backend python -c "from app.db.session import engine; print(engine.pool.status())"
```

---

## Rollback Procedure

### Application Rollback

```bash
# Rollback to previous version
kubectl rollout undo deployment/backend

# Check rollout status
kubectl rollout status deployment/backend
```

### Database Migration Rollback

```bash
# Rollback last migration
alembic downgrade -1

# Rollback to specific version
alembic downgrade <revision_id>
```

---

## Performance Tuning

### Database

- Increase connection pool size
- Add read replicas
- Optimize slow queries
- Add appropriate indexes

### Cache

- Increase Redis memory
- Configure eviction policies
- Use Redis cluster

### Application

- Increase worker count
- Configure async workers
- Enable response caching
- Optimize database queries
