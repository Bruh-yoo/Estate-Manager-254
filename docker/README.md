# Docker Compose

The canonical local service definition is the root [`docker-compose.yml`](../docker-compose.yml).
It includes PostgreSQL services, Redis, the API, frontend, workers, and
optional supporting services such as Weaviate, MinIO, and the mobile dev
container. Check the Compose file for current profiles, dependencies, and ports.

The frontend image is built from `frontend/Dockerfile`. The Compose file and
Dockerfiles are the source of truth; older notes about image IDs, mounts, or
container state may no longer apply.

Starting or recreating services can affect local state. Before running Compose
commands, review the target service and obtain any required approval. Never use
`docker compose down -v`, volume deletion, or volume-prune commands as routine
cleanup. Database and SilverBirch import operations remain gated; see the
[root README](../README.md).
