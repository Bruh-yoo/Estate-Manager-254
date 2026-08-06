# Maintenance Runbook

Routine operational tasks for keeping Estate Manager healthy in all environments.

## Database

### Run migrations
```bash
# Docker
docker-compose exec backend alembic upgrade head

# Kubernetes
kubectl exec -it deployment/backend -n estate-manager -- alembic upgrade head

# Local
cd backend && alembic upgrade head
```

### Roll back a migration
```bash
alembic downgrade -1                  # one step back
alembic downgrade <revision_id>       # specific revision
```

### Manual backup
```bash
# Docker
docker exec estate-postgres pg_dump -U estate_user estate_db | \
  gzip > backups/estate_$(date +%Y%m%d_%H%M%S).sql.gz

# Restore
gunzip -c backups/estate_<date>.sql.gz | \
  docker exec -i estate-postgres psql -U estate_user estate_db
```

Automated daily backups run at 02:00 UTC — see [Backup Strategy](docs/governance/BACKUP_STRATEGY.md).

## Dependencies

### Backend — update & audit
```bash
cd backend
poetry update                         # update within constraints
pip-audit                             # check for known CVEs
bandit -r app/                        # static security scan
```

### Frontend — update & audit
```bash
cd frontend
npm update
npm audit
npm audit fix
```

Dependabot PRs are raised automatically for both ecosystems — review and merge weekly.

## Logs

```bash
# Docker Compose
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs --tail=200 postgres

# Kubernetes
kubectl logs -f deployment/backend -n estate-manager
kubectl logs -f deployment/frontend -n estate-manager
```

## Health Checks

```bash
# Backend
curl http://localhost:8000/health

# Frontend (dev)
curl http://localhost:4028

# Database connection (inside backend container)
docker-compose exec backend python -c \
  "from app.db.session import engine; print(engine.pool.status())"
```

## Scaling

```bash
# Docker Compose
docker-compose up -d --scale backend=3

# Kubernetes — edit HPA or patch directly
kubectl scale deployment backend --replicas=3 -n estate-manager
```

## Rollback

```bash
# Kubernetes application rollback
kubectl rollout undo deployment/backend -n estate-manager
kubectl rollout status deployment/backend -n estate-manager

# Docker Compose — pin to a previous image tag in docker-compose.yml then:
docker-compose up -d
```

## Redis Cache

```bash
# Flush all cache (use with caution in production)
docker-compose exec redis redis-cli FLUSHALL

# Check memory usage
docker-compose exec redis redis-cli INFO memory
```

## Celery Workers

```bash
# Check worker status
docker-compose exec celery celery -A app.worker inspect active

# Restart workers
docker-compose restart celery
```

## Certificate Renewal

TLS certificates are managed by cert-manager in Kubernetes and renew automatically.
To force renewal:
```bash
kubectl delete certificate estate-manager-tls -n estate-manager
# cert-manager will re-issue within minutes
```

## Creating New Migrations

```bash
# Auto-generate from model changes
cd backend
alembic revision --autogenerate -m "add_payment_reference_to_contributions"

# Apply all pending migrations
alembic upgrade head

# Roll back one step
alembic downgrade -1

# Check current revision
alembic current

# View migration history
alembic history --verbose
```

## Routine Schedule

| Task | Frequency | Owner |
|------|-----------|-------|
| Review Dependabot PRs | Weekly | DevOps |
| Database backup verification | Weekly | DevOps |
| Security scan (bandit + pip-audit) | Weekly (CI) | CI/CD |
| Full DR exercise | Semi-annual | DevOps + DBA |
| Dependency major-version review | Quarterly | Tech Lead |
| Access review (RBAC audit) | Quarterly | Security Lead |

## Related Documents

- [Deployment Strategy](docs/governance/DEPLOYMENT_STRATEGY.md)
- [Disaster Recovery](docs/governance/DISASTER_RECOVERY.md)
- [Backup Strategy](docs/governance/BACKUP_STRATEGY.md)
- [Incident Response](docs/governance/INCIDENT_RESPONSE.md)
- [Deployment Guide](docs/deployment.md)
