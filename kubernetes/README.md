# Kubernetes manifests

Tracked manifests currently include a namespace, backend and frontend
Deployments/Services, and NetworkPolicies. There are no tracked ingress,
ConfigMap, database, or persistent-volume manifests in this directory.

These manifests are configuration artifacts, not proof of a running or
validated cluster. Review image names, resource settings, secrets, network
access, and target context before applying anything. No manifest was applied
as part of this documentation update.

See `namespace.yaml`, `backend-deployment.yaml`, `frontend-deployment.yaml`,
and `network-policy.yaml`. The
[root README](../README.md) links to the repository deployment guide.
