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

- the Next.js frontend dev server on `http://localhost:4028`
- the FastAPI backend import and auth regression runtime path under the PostgreSQL test DB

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