# Kubernetes

## Release Notes (2026-08-04)

### Verified Repository Baseline
- The Kubernetes workspace remains a deployment-oriented repository area for manifests, overlays, and ingress configuration
- The live application verification path is the Next.js frontend dev server and the FastAPI backend auth regression path under PostgreSQL
- Documentation now frames the directory as a deployment reference surface rather than a future-only placeholder

## Purpose

Kubernetes manifests for:
- **Deployments** - Application deployments
- **Services** - Service definitions
- **Ingress** - External access configuration
- **ConfigMaps** - Configuration management
- **Secrets** - Secret management
- **PersistentVolumes** - Storage configuration

## Current State

The following manifests are present in the repository:

```
kubernetes/
├── namespace.yaml
├── backend-deployment.yaml
├── frontend-deployment.yaml
└── README.md
```

## Planned Structure

> The directory layout below is the target structure. Overlays and additional manifests will be added as the production deployment matures.

```
kubernetes/
├── base/
│   ├── backend-deployment.yaml
│   ├── backend-service.yaml
│   ├── postgres-statefulset.yaml
│   ├── redis-deployment.yaml
│   └── minio-deployment.yaml
├── overlays/
│   ├── development/
│   ├── staging/
│   └── production/
├── ingress/
│   └── estate-manager-ingress.yaml
└── README.md
```

## Implementation Notes

- Kustomize for environment-specific overlays
- Helm charts for complex deployments
- Horizontal pod autoscaling
- Pod disruption budgets for high availability