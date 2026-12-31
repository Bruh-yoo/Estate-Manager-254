# Configuration

This directory currently contains no tracked configuration files. Configuration
examples and service settings are located alongside the components that use
them:

- Root: [`.env.example`](../.env.example)
- Backend: [`backend/.env.example`](../backend/.env.example)
- Frontend: [`frontend/.env.local.example`](../frontend/.env.local.example)
- Mobile: [`mobile/.env.example`](../mobile/.env.example)
- Local services: [`docker-compose.yml`](../docker-compose.yml)

These files list setting names and sample values; they are not a source for
production credentials. Keep actual credentials out of Git and do not print
secret values in logs or reports. Do not assume that Kubernetes, Vault, or
environment-specific overlays exist in this directory.
