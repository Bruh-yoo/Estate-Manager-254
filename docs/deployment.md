# Deployment Guide

## Release Notes (2026-08-04)

### Verified Deployment Baseline
- **Frontend runtime**: `next dev -p 4028` served successfully on `http://localhost:4028`
- **Backend runtime**: app import and auth regression path validated under local Postgres settings
- **Compose orchestration**: repository-level docker compose remains available, but the direct frontend dev entrypoint is the verified live path for local serving

### Current Environment Mapping
| Service | Verified Local Target | Notes |
|---------|----------------------|-------|
| Frontend | `http://localhost:4028` | Verified via Next.js dev server |
| Backend | `http://localhost:8000` | API runtime path is defined via FastAPI |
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
git clone https://github.com/Bryan-LABS/estate-manager.git
cd estate-manager

# Create environment file
cp .env.example .env

# Start all services
docker-compose up -d

# Run database migrations
docker-compose exec backend alembic upgrade head

# Access the services
# Backend API: http://localhost:8000
# Frontend: http://localhost:3000
# MinIO Console: http://localhost:9001
# Flower: http://localhost:5555 (deferred — see note below)
```

### Services

| Service | Port | Description |
|---------|------|-------------|
| postgres | 5432 | PostgreSQL database |
| redis | 6379 | Redis cache and queue |
| backend | 8000 | FastAPI backend |
| frontend | 3000 | Next.js frontend |
| celery | - | Background worker (deferred until Phase 2) |
| flower | 5555 | Celery monitoring (deferred until Phase 2) |
| minio | 9000/9001 | Object storage |

### Environment Variables

Create a `.env` file with the following variables:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://estate_user:estate_password@postgres:5432/estate_db

# Redis
REDIS_URL=redis://redis:6379/0

# Security
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-key-here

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

### GitHub Actions

The CI/CD pipeline is defined in `.github/workflows/ci.yml`:

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
          pip install -r backend/requirements-dev.txt
      - name: Run tests
        run: pytest backend/tests/ --cov=app

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v3
      - name: Build and push Docker images
        run: |
          docker build -t estate-manager/backend:latest backend/
          docker push estate-manager/backend:latest
```

### Pipeline Stages

1. **Test Stage**
   - Run unit tests
   - Run integration tests
   - Check code coverage
   - Lint code

2. **Build Stage**
   - Build Docker images
   - Push to container registry
   - Run security scans

3. **Deploy Stage**
   - Deploy to staging (on develop branch)
   - Deploy to production (on main branch)
   - Run database migrations
   - Health checks

---

## Monitoring

### Health Check Endpoint

```
GET /health
```

Response:
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

### Metrics Endpoint

```
GET /metrics
```

Returns Prometheus metrics for:
- Request count
- Request duration
- Database connection pool
- Cache hit rate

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
docker exec estate-postgres pg_dump -U estate_user estate_db > backup.sql

# Restore backup
docker exec -i estate-postgres psql -U estate_user estate_db < backup.sql
```

### Automated Backups

Configure cron job for daily backups:

```bash
# Daily backup at 2 AM
0 2 * * * docker exec estate-postgres pg_dump -U estate_user estate_db > /backups/estate_$(date +%Y%m%d).sql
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

# Scale workers
# docker-compose up -d --scale celery=2  # Celery deferred until Phase 2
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