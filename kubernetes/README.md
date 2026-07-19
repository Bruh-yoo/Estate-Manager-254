# Kubernetes

This directory will contain Kubernetes deployment configurations.

## Purpose

Kubernetes manifests for:
- **Deployments** - Application deployments
- **Services** - Service definitions
- **Ingress** - External access configuration
- **ConfigMaps** - Configuration management
- **Secrets** - Secret management
- **PersistentVolumes** - Storage configuration

## Planned Structure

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