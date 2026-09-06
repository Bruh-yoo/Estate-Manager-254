# Documentation Audit Report

**Date**: 2026-08-04
**Repository**: Bruh-yoo/Estate-Manager-254 (branch master)
**Objective**: Make the repo installable, buildable, and testable by a new developer; align all documentation with the actual implementation.

---

## Summary of Changes

| Finding | Severity | File(s) Changed | Status |
|---------|----------|-----------------|--------|
| C1 | Critical | `docker-compose.yml` | No change needed — already uses `postgresql+asyncpg://` |
| C2 | Critical | `.env.example`, `docs/deployment.md`, `README.md` | Fixed |
| C3 | Critical | `.github/workflows/ci.yml` | Fixed |
| H1 | High | `README.md` | Fixed |
| H2 | High | `README.md`, `backend/README.md` | Fixed |
| H3 | High | `docs/deployment.md` | Fixed |
| H4 | High | `.env.example` | Fixed |
| H5 | High | `.env.example`, `docs/architecture.md` | Fixed |
| M1 | Medium | `README.md` | Fixed |
| M2 | Medium | `docs/history/` (new) | Fixed |
| M3 | Medium | `backend/app/main.py` | No change needed — already uses lifespan context manager |
| M4 | Medium | `docs/deployment.md` | Fixed |
| M5 | Medium | `docs/deployment.md` | Fixed |
| L1 | Low | `docs/DOCUMENTATION_AUDIT_REPORT.md` | This file |

---

## Detailed Findings and Resolutions

### C1 — docker-compose.yml DATABASE_URL scheme (Critical)

**Finding**: The task required verifying that `DATABASE_URL` in `docker-compose.yml` uses `postgresql+asyncpg://` for the backend, worker, and beat services.

**Verification**: All three services already use `postgresql+asyncpg://` — confirmed by reading the file. No change was required.

---

### C2 — Frontend port inconsistency (Critical)

**Finding**: Multiple files referenced port 3000 for the frontend while the actual runtime uses port 4028 (`next dev -p 4028` in `package.json`). Additionally, `.env.example` used the wrong `DATABASE_URL` scheme (`postgresql://` instead of `postgresql+asyncpg://`) and `QUICKBOOKS_REDIRECT_URI` pointed to port 3000.

**Files changed**:
- `.env.example` — rewrote entirely: fixed `DATABASE_URL` to `postgresql+asyncpg://`, fixed `QUICKBOOKS_REDIRECT_URI` to port 8000 (backend), added REQUIRED/OPTIONAL grouping, removed Pinecone (not used), kept Weaviate only
- `docs/deployment.md` — fixed quick-start comment from `http://localhost:3000` to `http://localhost:4028`
- `README.md` — quick-start block already correct; verified consistent

**Decision**: Standardise on port **4028** throughout (matches `package.json`, `frontend/Dockerfile`, `docker-compose.yml`). The `BACKEND_CORS_ORIGINS` default in `config.py` already includes both 3000 and 4028 — left as-is to avoid breaking any existing local setups.

---

### C3 — CI deploy job broken artifact reference (Critical)

**Finding**: The `deploy` job in `.github/workflows/ci.yml` contained an `actions/download-artifact@v4` step referencing `backend-artifact` — an artifact that is never uploaded by any preceding job. This causes the deploy job to fail on every push to main.

**File changed**: `.github/workflows/ci.yml`

**Fix**: Removed the broken `download-artifact` step. Replaced the placeholder `echo` deploy step with a gated step that:
- Checks whether `SSH_HOST` secret is configured
- Exits cleanly with an informative message if not set
- Includes a commented-out `kubectl apply -f kubernetes/` for when K8s is ready
- Documents the three required secrets (`SSH_KEY`, `SSH_HOST`, `SSH_USER`) in a comment

---

### H1 — README directory tree lists non-existent directories (High)

**Finding**: The `## Architecture` section listed 30+ directories including `finance/`, `maintenance/`, `visitor/`, `gate/`, `cctv/`, `documents/`, `knowledgebase/`, `emails/`, `chat/`, `rag/`, `workflows/` — none of which exist at the repo root. It also omitted directories that do exist: `frontend-mobile/`, `configs/`, `assets/`, `MSBE/`.

**File changed**: `README.md`

**Fix**: Replaced the fictional tree with the actual top-level layout observed in the repository. Renamed section from `## Architecture` to `## Repository Layout`. Scaffold-only directories are annotated with `(scaffold)`.

---

### H2 — Install command inconsistent with CI (High)

**Finding**: `README.md` and `backend/README.md` both instructed `poetry install` for the backend. The actual CI and Docker workflow uses `pip install -r requirements.lock.txt -r requirements-dev.txt`. This means a developer following the README would have a different environment from CI.

**Files changed**:
- `README.md` — changed backend install guidance to `pip install -r requirements.lock.txt -r requirements-dev.txt`; added the canonical pinned install note before local runtime setup
- `backend/README.md` — same fix; added note that `pyproject.toml`/`poetry.lock` exist for tooling compatibility but `requirements.lock.txt` is the canonical pinned install used by CI and Docker

---

### H3 — docs/deployment.md stale embedded CI YAML (High)

**Finding**: The CI/CD section embedded a stale YAML snippet that differed from the real workflow in multiple ways (wrong action versions, `poetry install` instead of pip, missing jobs, wrong registry). Embedding a copy creates a maintenance burden and misleads developers.

**File changed**: `docs/deployment.md`

**Fix**: Removed the embedded YAML entirely. Replaced with a summary table of the four actual jobs (`backend-test`, `frontend-test`, `build-and-push`, `deploy`) with their triggers and descriptions. Added a link to the source file as the single source of truth.

---

### H4 — .env.example missing REQUIRED/OPTIONAL grouping (High)

**Finding**: `.env.example` had no indication of which variables are mandatory vs optional. `SECRET_KEY` and `JWT_SECRET_KEY` cause startup failures if missing (enforced by validators in `config.py`), but this was not communicated. Also contained both Pinecone and Weaviate vars despite the code (`ai/services/rag.py`) only using Weaviate.

**File changed**: `.env.example`

**Fix**: Rewrote with three clear sections:
1. `REQUIRED` — `SECRET_KEY`, `JWT_SECRET_KEY`, `DATABASE_URL` (with correct `postgresql+asyncpg://` scheme), `REDIS_URL`
2. `APP` — sensible defaults, can be overridden
3. `OPTIONAL` — all integration vars (leave blank to disable)

Removed Pinecone vars. Added comment confirming Weaviate is the vector DB used by `ai/services/rag.py`.

---

### H5 — Vector DB ambiguity: Pinecone vs Weaviate (High)

**Finding**: `.env.example` listed both `PINECONE_*` and `WEAVIATE_*` variables. `docs/architecture.md` mentioned "Vector Database" generically. Code inspection of `ai/services/rag.py` confirmed: the `_get_vector_store()` method imports and instantiates `weaviate.Client` — Pinecone is not referenced anywhere in the codebase.

**Files changed**:
- `.env.example` — removed all `PINECONE_*` vars; kept `WEAVIATE_URL` and `WEAVIATE_API_KEY` with a clarifying comment
- `docs/architecture.md` — the "Vector Database" reference is generic enough to remain; no change needed there

---

### M1 — No honest status section in README (Medium)

**Finding**: The README contained only a "Runtime Verification ✅ Confirmed" section. Root-level files like `DEPLOYMENT_READY.md` and `MASTER_COMPLETION_REPORT.md` made "100% complete / zero technical debt / production ready" claims that contradict the actual state (partial test coverage, incomplete K8s/Terraform, gated deploy job).

**File changed**: `README.md`

**Fix**: Replaced the "Runtime Verification" section with a "Current Status & Known Limitations" table that honestly states the status of each area (backend, frontend, mobile, AI, test coverage, Kubernetes, Terraform, CI deploy, Celery, Flower).

---

### M2 — Root cluttered with overlapping completion reports (Medium)

**Finding**: 15 overlapping completion/status/audit report files at the repo root (`DEPLOYMENT_READY.md`, `FINAL_DELIVERY_SUMMARY.md`, `MASTER_COMPLETION_REPORT.md`, etc.) created confusion about which document reflects current state.

**Action**: Moved all 15 files to `docs/history/`. Created `docs/history/README.md` explaining their purpose and directing readers to `README.md` as the single source of truth. Content is preserved — nothing deleted.

---

### M3 — Deprecated @app.on_event startup handler (Medium)

**Finding**: The task requested migrating a deprecated `@app.on_event("startup")` handler to a lifespan context manager.

**Verification**: `backend/app/main.py` already uses `@asynccontextmanager async def lifespan(app: FastAPI)` — the migration was already done. No change required.

---

### M4 — /metrics endpoint documented but not implemented (Medium)

**Finding**: `docs/deployment.md` documented a `GET /metrics` endpoint returning Prometheus metrics. No such endpoint exists in `backend/app/main.py` or any router.

**File changed**: `docs/deployment.md`

**Fix**: Removed the `/metrics` section entirely. The `/health` endpoint (which is implemented) is retained.

---

### M5 — Celery marked "deferred" in deployment docs (Medium)

**Finding**: `docs/deployment.md` services table listed Celery worker and beat as "deferred until Phase 2". Both `worker` and `beat` services are fully defined in `docker-compose.yml`.

**File changed**: `docs/deployment.md`

**Fix**: Updated services table to show `worker` and `beat` as active. Updated the horizontal scaling section to use the correct service name (`worker` not `celery`). Noted Flower as not present in compose rather than "deferred".

---

### L1 — This audit report (Low)

**File created**: `docs/DOCUMENTATION_AUDIT_REPORT.md` (this file)

---

## Remaining Recommendations

These items are out of scope for documentation fixes but should be tracked as engineering work:

| ID | Priority | Recommendation |
|----|----------|---------------|
| R1 | High | Implement missing tests to reach the documented 95% backend / 90% frontend coverage targets. Currently only auth, RBAC, governance, and a few endpoint suites pass. |
| R2 | High | Complete Kubernetes overlays (`kubernetes/overlays/staging/`, `kubernetes/overlays/production/`) before any production deployment. |
| R3 | High | Complete Terraform environment directories (`terraform/environments/development/`, `staging/`, `production/`) before cloud provisioning. |
| R4 | High | Configure `SSH_KEY`, `SSH_HOST`, `SSH_USER` repository secrets and replace the gated deploy step with a real `kubectl apply` or SSH-based deploy. |
| R5 | Medium | Add an automated database backup service (e.g., a `backup` container in `docker-compose.yml` running `pg_dump` on a cron schedule) rather than relying on a manual cron job documented in the deployment guide. |
| R6 | Medium | Wire Weaviate end-to-end in `ai/services/rag.py` — the `index_document` method creates embeddings but does not store them; `query` retrieves embeddings but does not search the vector store. |
| R7 | Medium | Add ADR-0005 documenting the AI provider refactor (referenced in `AI_PROVIDER_REFACTOR_REPORT.md`). |
| R8 | Low | Wire Jest coverage parsing in `verify-tests.sh` to enforce the 90% frontend coverage target (currently hardcoded to 0). |
| R9 | Low | Add Playwright or Cypress E2E tests and document setup in `CONTRIBUTING.md`. |

---

## Verification Checklist

After applying these changes, a new developer should be able to:

- [ ] `cp .env.example .env` and understand which vars are required vs optional
- [ ] `docker-compose up -d` — backend starts without async-driver error (DATABASE_URL already correct)
- [ ] `docker-compose exec backend alembic upgrade head` — migrations run
- [ ] `curl http://localhost:8000/health` — returns `{"status":"healthy"}`
- [ ] `curl http://localhost:4028` — frontend responds
- [ ] `cd backend && pip install -r requirements.txt -r requirements-dev.txt && DATABASE_URL=postgresql+asyncpg://test_user:test_password@localhost:5433/test_estate_db pytest tests/ -q` — tests pass (use port 5433 for the `postgres-test` container)
- [ ] Push to main — CI runs `backend-test` + `frontend-test` + `build-and-push`; `deploy` job exits cleanly without failing on missing artifact
