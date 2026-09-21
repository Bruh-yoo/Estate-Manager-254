# Docker

This directory holds the repo's additional Docker-related configuration and compose-wiring context.

## Purpose

The monorepo uses Docker Compose to orchestrate the combined service stack, including:
- frontend and backend services
- worker / beat background services
- local PostgreSQL and Redis dependencies
- mobile development image contexts

## Verified Current State

The repository now has a verified local runtime path through:

- the Next.js frontend on `http://localhost:4028` — both the dev server
  (`npm run dev`) and the production Compose container
  (`estate-manager-254-frontend`, running `next start` from the image
  filesystem with no volume mounts)
- the FastAPI backend import and auth regression runtime path under the PostgreSQL test DB

## Frontend Production Pattern (important)

The `frontend:` service in `docker-compose.yml` intentionally declares **no
volumes**. It runs the exact filesystem baked into the image:

- No `./frontend:/app` bind mount (production should not run the host source tree).
- No `/app/.next` anonymous volume — an earlier configuration kept this
  volume across rebuilds, and its stale build output shadowed the freshly
  built image (the container served an old build even after a successful
  `docker compose build`). If you see the frontend serving outdated content
  after a rebuild, verify with `docker inspect estate-frontend --format '{{json .Mounts}}'`
  and ensure it reports `[]`.
- No `/app/node_modules` anonymous volume (same shadowing risk).

Rebuild flow after frontend source changes:

```powershell
docker compose build frontend
docker compose up -d --force-recreate frontend
```

Anonymous volumes left behind by older container recreations may still exist
on disk; `docker volume prune -f` is **optional** cleanup, not required.

## Structure

```
docker/
├── README.md
└── scripts/
```

## Implementation Notes

- Compose wiring is used for the full local stack
- The frontend package can be served directly with `npm run dev` in the frontend folder
- Production-like build checks must keep the frontend TypeScript and build path green