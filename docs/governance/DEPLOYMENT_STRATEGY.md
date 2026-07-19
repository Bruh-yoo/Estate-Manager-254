---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/governance/DISASTER_RECOVERY.md"
  - ".github/workflows/cd.yml"
---

# Deployment Strategy

## Overview

This document defines the deployment strategy for Estate Manager, ensuring reliable, secure, and auditable deployments.

## Deployment Environments

### Development

- **Purpose**: Active development and testing
- **URL**: dev.estate-manager.co.ke
- **Database**: Development PostgreSQL instance
- **Access**: Developers only

### Staging

- **Purpose**: Pre-production testing
- **URL**: staging.estate-manager.co.ke
- **Database**: Staging PostgreSQL (production copy)
- **Access**: QA team, selected users

### Production

- **Purpose**: Live system for users
- **URL**: estate-manager.co.ke
- **Database**: Production PostgreSQL cluster
- **Access**: All users

## Deployment Process

### CI/CD Pipeline

```
Push to develop -> CI Tests -> Build -> Deploy to Staging
Push to main -> CI Tests -> Security Scan -> Build -> Deploy to Production
```

### Deployment Steps

1. **Pre-deployment**
   - Run all tests
   - Security scan
   - Code review approval

2. **Deployment**
   - Build Docker images
   - Push to container registry
   - Update Kubernetes manifests
   - Deploy to environment

3. **Post-deployment**
   - Health checks
   - Smoke tests
   - Monitor metrics

## Release Management

### Version Numbering

- **Format**: Semantic Versioning (MAJOR.MINOR.PATCH)
- **Source**: `pyproject.toml` and `package.json`
- **Tags**: Git tags for each release

### Release Types

| Type | Branch | Criteria |
|------|--------|----------|
| Major | release/* | Breaking changes |
| Minor | release/* | New features |
| Patch | hotfix/* | Bug fixes |

### Release Process

1. Create release branch from `develop`
2. Update version numbers
3. Run full test suite
4. Create PR to `main`
5. After merge, create Git tag
6. Deploy to production
7. Merge `main` back to `develop`

## Deployment Strategies

### Blue-Green Deployment

- Two identical environments
- Switch traffic between environments
- Zero downtime deployments
- Quick rollback capability

### Canary Deployment

- Deploy to small subset of users
- Monitor for issues
- Gradually increase traffic
- Used for high-risk changes

### Rolling Update

- Update pods one by one
- Maintain service availability
- Default strategy for most deployments

## Infrastructure

### Kubernetes Manifests

```
kubernetes/
├── base/
│   ├── backend/
│   ├── frontend/
│   └── database/
├── staging/
└── production/
```

### Helm Charts

- Parameterized configurations
- Environment-specific values
- Version-controlled charts

## Monitoring

### Health Checks

- **Liveness**: Is the application running?
- **Readiness**: Is the application ready to serve traffic?
- **Startup**: Is the application starting correctly?

### Metrics

- Deployment success rate
- Rollback frequency
- Deployment duration
- Error rates post-deployment

## Rollback Procedures

### Automated Rollback

- Triggered on health check failure
- Rollback to previous version
- Alert on rollback

### Manual Rollback

```bash
# Rollback to previous deployment
kubectl rollout undo deployment/backend

# Verify rollback
kubectl rollout status deployment/backend
```

## Security

### Image Security

- Scan images for vulnerabilities
- Sign images with Cosign
- Verify signatures on deploy

### Secrets Management

- Kubernetes Secrets for sensitive data
- External secrets operator
- Automatic secret rotation

## Related Documents

- [Disaster Recovery](DISASTER_RECOVERY.md)
- [CI/CD Workflows](.github/workflows/)
- [Security Standards](docs/standards/SECURITY_STANDARDS.md)