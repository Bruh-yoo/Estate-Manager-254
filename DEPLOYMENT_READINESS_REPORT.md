# DEPLOYMENT READINESS REPORT
**Estate Manager 254 — Pre-Deployment Security & Release Audit**
**Audit Date:** 2026-08-04
**Auditor:** Independent Release Auditor / Principal Security Engineer
**Repo:** `c:\Users\Administrator\Documents\GitHub\Estate-Manager-254`
**Last Commit Reviewed:** `7d0ff7a`

---

## EXECUTIVE SUMMARY — GO / NO-GO

**NO-GO. Do not deploy to production.**

The system has a solid architectural foundation — JWT with RS256, MFA enforcement in the auth path, token blacklisting, rate limiting, structured logging, and a working test suite. However, there are **5 Blocking findings** that must be resolved before any production deployment. The most critical: dev-value secrets are committed to the repository in `.env.development` (tracked by git), the `backend/.env` file exists on disk with dev credentials, the generic 500 exception handler leaks the raw exception message (`str(exc)`) to API clients in all environments, two high-traffic endpoints (`POST /security/gate/entry` and `POST /gate/validate`) have no authentication at all, and the MFA enforcement gate has a logic flaw that allows privileged users who have never enrolled MFA to receive full tokens. Additionally, all Python dependencies use floating `>=` version ranges with no lock file used in the Docker build, and the Kubernetes manifests reference a port (3000) that does not match the actual frontend container port (4028).

---

## FINDINGS TABLE

| # | Severity | Area | Finding | Evidence | Recommended Action | Blocking Y/N |
|---|----------|------|---------|----------|--------------------|--------------|
| F-01 | **Critical** | Secrets / Config | `.env.development` committed to git with `dev-secret-key-do-not-use-in-production`, `dev-jwt-secret-key-do-not-use-in-production`, `minioadmin123`, `dev-openai-key`, etc. | `git grep "dev-secret-key"` → `.env.development`; file is tracked (`git ls-files` confirms). | Rotate all values. Remove from git history with `git filter-repo`. Add `.env.development` to `.gitignore`. | **Y** |
| F-02 | **Critical** | API Security | `POST /security/gate/entry` has no authentication dependency — any unauthenticated caller can write gate entry records. | `backend/app/api/v1/endpoints/security.py` lines 248–270: `gate_entry()` has no `Depends(get_current_user)`. | Add `_: dict = Depends(get_current_user)` to the endpoint signature. | **Y** |
| F-03 | **Critical** | API Security | `POST /gate/validate` (gate module) has no authentication. | `backend/app/api/v1/endpoints/gate.py` lines 43–57: `validate_access()` has no auth dependency. | Add auth dependency or document and justify the public-access design decision. | **Y** |
| F-04 | **Critical** | Error Handling / Info Leak | Generic 500 handler returns `str(exc)` — raw Python exception text — in the `errors[].message` field in all environments, including production. | `backend/app/core/exceptions.py` line 155: `errors=[ErrorResponse(code="INTERNAL_ERROR", message=str(exc))]`. | Replace `str(exc)` with a static string (e.g., `"An unexpected error occurred"`). Log the real exception server-side. | **Y** |
| F-05 | **High** | Authentication / MFA | MFA enforcement for privileged roles is conditional on `user.mfa_enabled`. A privileged user who has never enrolled MFA bypasses the check entirely and receives full tokens. The login endpoint returns `mfa_enrollment_required: True` but still issues a full `mfa_token` that can be exchanged for full access tokens via `/auth/mfa/login` if the user somehow has `mfa_secret` set. More critically, `get_current_user` in `deps.py` only blocks if `user.mfa_enabled AND NOT mfa_auth` — a privileged user with `mfa_enabled=False` passes through unconditionally. | `backend/app/core/deps.py` lines 95–100; `backend/app/api/v1/endpoints/auth.py` lines 107–120. | For privileged roles, block token issuance entirely until MFA is enrolled. The `mfa_enrollment_required` path must not issue any usable token. | **Y** |
| F-06 | **High** | Build / Dependencies | All Python production dependencies use floating `>=` ranges (`requirements.txt`). The Docker build runs `pip install -r requirements.txt` without a lock file, meaning a fresh build can pull different package versions than what was tested. `poetry.lock` exists but is not used in the Dockerfile. | `backend/requirements.txt` (all lines); `backend/Dockerfile` line 14: `RUN pip install --no-cache-dir -r requirements.txt`. | Either switch the Dockerfile to `pip install` from `poetry.lock` (`poetry export -f requirements.txt --without-hashes`) or generate a `requirements.txt` with pinned versions from the lock file. | **Y** |
| F-07 | **High** | Kubernetes / Config | `frontend-deployment.yaml` probes and container port reference port `3000`, but the frontend Dockerfile and `package.json` use port `4028`. The K8s service will route to a dead port. | `kubernetes/frontend-deployment.yaml` lines 24, 31, 37 (`port: 3000`); `frontend/Dockerfile` line 36 (`ENV PORT=4028`). | Change all port references in `frontend-deployment.yaml` to `4028`. | **Y** |
| F-08 | **Medium** | Secrets / Config | `backend/.env` exists on disk with dev credentials. It is not currently tracked by git (confirmed via `git ls-files`), but it is present in the working tree and could be accidentally committed or read by anyone with filesystem access to the dev machine. | File present at `backend/.env`; `.gitignore` correctly lists `backend/.env` but the file exists. | Delete `backend/.env` from the working tree. Developers should use environment variables or a secrets manager, not a committed `.env` file. | N |
| F-09 | **Medium** | Secrets / Config | `MINIO_SECURE=false` in `backend/.env` and `.env.development`. MinIO connections are unencrypted in the dev config. If this value is accidentally carried into production (e.g., via a misconfigured deploy), document storage traffic is plaintext. | `backend/.env` line 57; `.env.development` line 50. | Ensure `MINIO_SECURE=true` is enforced in production. The `config.py` default is already `True` — verify the deploy pipeline does not override it. | N |
| F-10 | **Medium** | SCA / CVE | `pip_audit_report.json` (dated from a prior run) shows `ecdsa==0.19.2` with **PYSEC-2026-1325 / CVE-2024-23342** (Minerva timing attack, no fix available). This is a transitive dependency of `python-jose`. | `backend/pip_audit_report.json` — `ecdsa` entry with `vulns: [PYSEC-2026-1325]`. | Evaluate whether `python-jose` can be replaced with `PyJWT` (already present as a transitive dep) which does not use `ecdsa`. The RS256 path in use does not invoke ECDSA, but the vulnerable library is still loaded. Document the risk acceptance if not replaced. | N |
| F-11 | **Medium** | Authorization | `security.py` endpoints (cameras, incidents, gate entries, patrols) use only `get_current_user` with no role or permission check. Any authenticated user — including a regular resident — can create/update CCTV cameras and security incidents. | `backend/app/api/v1/endpoints/security.py` — all route handlers use `_: dict = Depends(get_current_user)` with no `require_roles` or `require_permissions`. | Add `require_roles("security", "admin", "superadmin")` or equivalent permission checks to write endpoints. | N |
| F-12 | **Medium** | Authorization | `visitor.py` endpoints have no role/permission checks beyond authentication. Any authenticated user can register visitors and check them in/out. | `backend/app/api/v1/endpoints/visitor.py` — all handlers use only `get_current_user`. | Add appropriate role checks (e.g., `security`, `admin`, or the requesting member's own ID). | N |
| F-13 | **Medium** | Logging | `AuditService.log_action` exists and is well-structured, but it is **not called** from any of the auth endpoints (login, logout, MFA verify, token refresh). Privileged actions are not being audit-logged in the live code path. | `backend/app/services/audit.py` — service exists; `backend/app/api/v1/endpoints/auth.py` — no `AuditService.log_action` calls. | Call `AuditService.log_action` on login success/failure, logout, MFA enable/disable, and token refresh. | N |
| F-14 | **Medium** | CI/CD | Security scan jobs (`bandit`, `pip-audit`) in `security.yml` use `|| true` — failures do not block the pipeline. A critical vulnerability would be reported but would not stop a merge or build. | `.github/workflows/security.yml` lines 26, 31: `pip-audit ... || true`; `bandit ... || true`. | Remove `|| true` from security scan steps, or set `continue-on-error: false` and define a severity threshold that blocks. | N |
| F-15 | **Low** | Config | `config.py` default for `HOST` is `"0.0.0.0"` (Bandit B104 finding). In a containerised deployment this is expected, but the default should be `"localhost"` with the Dockerfile/compose overriding it explicitly. | `backend/app/core/config.py` line 50; `backend/bandit_report.json` B104 finding. | Change default to `"localhost"`. Override to `0.0.0.0` only in the Dockerfile CMD or compose environment. | N |
| F-16 | **Low** | Test Coverage | Frontend test suite runs with `--passWithNoTests`. There are effectively zero frontend tests. The CI job passes regardless. | `.github/workflows/ci.yml` line 57: `npm run test -- --passWithNoTests`; `frontend/src/test/` directory exists but no test files were found in scope. | Write at minimum auth flow and critical path tests. Remove `--passWithNoTests` once tests exist. | N |
| F-17 | **Low** | Documentation | `backend/.env.example` references `PINECONE_API_KEY`, `PINECONE_ENVIRONMENT`, `PINECONE_INDEX` — but the root `.env.example` and the RAG service (`ai/services/rag.py`) use Weaviate, not Pinecone. The backend example is stale. | `backend/.env.example` lines 43–45 vs. root `.env.example` which correctly documents Weaviate. | Remove Pinecone vars from `backend/.env.example`; add `WEAVIATE_URL` and `WEAVIATE_API_KEY`. | N |
| F-18 | **Low** | Documentation | `docs/deployment.md` references `git clone https://github.com/Bryan-LABS/estate-manager.git` but the actual repo is `https://github.com/Bruh-yoo/Estate-Manager-254`. | `docs/deployment.md` Quick Start section vs. `README.md` line 1. | Update the clone URL. | N |
| F-19 | **Low** | Operational | The `/health` endpoint returns `{"status": "healthy", "version": "..."}` without checking database or Redis connectivity. A pod with a broken DB connection will report healthy to the load balancer. | `backend/app/main.py` lines 100–107 — no DB/Redis probe. | Add async DB ping and Redis ping to the health check response. | N |

---

## SECTION-BY-SECTION STATUS

### 1. Build & Dependencies

**Status: PARTIAL**

- **Clean build:** The Docker build is deterministic in structure but uses floating `>=` version ranges in `requirements.txt` without a lock file in the build step. A fresh build on a different day can produce different package versions. **FAIL** (F-06).
- **Pinned versions:** Python — not pinned in the build path. `poetry.lock` exists but is unused by the Dockerfile. Frontend — `package.json` uses `^` ranges; `npm ci` is used in CI which respects `package-lock.json`, so frontend is acceptable. **PARTIAL**.
- **CVEs:** `pip_audit_report.json` shows one known vulnerability: `ecdsa 0.19.2` / CVE-2024-23342 (Minerva timing attack, no fix available). All other scanned packages show no vulns. Frontend SCA not run in this environment. **PARTIAL** (F-10).
- **Unused dependencies:** Not formally audited; `psycopg2-binary` is present alongside `asyncpg` — the sync driver is only needed for Alembic migrations, which is acceptable.
- **Build artifacts / secrets:** Docker images are built from source; `.dockerignore` files exist in both `backend/` and `frontend/`. The backend `.dockerignore` should be verified to exclude `.env` files — not checked in this pass. Source maps: Next.js production build disables source maps by default. **PASS** (conditional).

### 2. Configuration & Secrets

**Status: FAIL**

- **Hardcoded secrets in source:** `.env.development` is committed to git and contains `dev-secret-key-do-not-use-in-production`, `dev-jwt-secret-key-do-not-use-in-production`, `minioadmin123`, `dev-openai-key`, and placeholder Twilio/M-Pesa/WhatsApp tokens. These are labelled "dev" but are real strings in the git history. **FAIL** (F-01).
- **`backend/.env` on disk:** Present with identical dev credentials. Not in git history (confirmed), but present on the filesystem. **FAIL** (F-08).
- **Fail-fast on missing required vars:** `main.py` lifespan checks `JWT_SECRET_KEY` and `SECRET_KEY` at startup and raises `RuntimeError` if missing. `config.py` validates `POSTGRES_PASSWORD` in production. **PASS**.
- **Separate dev/prod configs:** `ENVIRONMENT=production` triggers `DEBUG=False` enforcement and Sentry warning. `docker-compose.yml` uses `${SECRET_KEY:?SECRET_KEY is required}` syntax which fails fast. **PASS**.
- **Doc/code drift on env vars:** `backend/.env.example` references Pinecone; actual code uses Weaviate. **FAIL** (F-17).

### 3. Authentication & Authorization

**Status: PARTIAL**

- **MFA enforcement — code path traced:**
  - `POST /auth/login` → if `user.mfa_enabled`, returns `mfa_token` only. If privileged and `not mfa_enabled`, returns `mfa_enrollment_required` with a token. **Gap:** this token is a valid MFA-type JWT; if the user somehow has `mfa_secret` set (e.g., via direct DB write), they can call `/auth/mfa/login` and get full tokens. More critically, `get_current_user` in `deps.py` only enforces MFA if `user.mfa_enabled AND NOT mfa_auth` — a privileged user with `mfa_enabled=False` passes through with no MFA check. **FAIL** (F-05).
- **Per-endpoint authorization:** Core financial endpoints (payments, contributions, members, properties) use `require_permissions()`. Security, visitor, and gate endpoints use only `get_current_user` with no role/permission check. **PARTIAL** (F-11, F-12).
- **Unauthenticated endpoints:** `POST /security/gate/entry` and `POST /gate/validate` have no auth dependency. **FAIL** (F-02, F-03).
- **Token expiry/rotation/revocation:** Access tokens expire in 30 min, refresh tokens in 7 days. Refresh Token Rotation (RTR) is implemented — used JTIs are blacklisted and reuse triggers full session revocation. Token blacklist uses Redis with TTL. If Redis is unavailable, `blacklist_service.redis = None` and all blacklist checks return `False` (silently fail open). **PARTIAL** — the Redis fail-open behaviour is a risk but not blocking.
- **Session revocation:** `revoke_user_sessions` sets a 24-hour Redis key. After 24 hours, revoked sessions become valid again if the user still holds a valid refresh token. **PARTIAL**.

### 4. API & Input Handling

**Status: PARTIAL**

- **Input validation:** Pydantic v2 schemas on all endpoints. FastAPI enforces schema validation automatically. **PASS**.
- **Rate limiting:** `slowapi` is configured. Login is limited to 5/minute, register to 3/minute, refresh to 10/minute. The limiter instance in `auth.py` is a local instance, not the app-state limiter from `middleware.py` — this means the rate limit handler registered in middleware may not fire for auth endpoint limits. Functional but architecturally inconsistent. **PARTIAL**.
- **Request size limits:** 10MB limit enforced via streaming middleware in `middleware.py`. **PASS**.
- **Error responses leaking internals:** Generic 500 handler returns `str(exc)` to the client. **FAIL** (F-04).

### 5. Data & Database

**Status: UNVERIFIABLE-HERE (partial)**

- **Encryption at rest:** Not verifiable without access to the running infrastructure. The deployment guide mentions "Encryption at rest for database" but this is an infrastructure-level claim that requires the actual Postgres/cloud config to verify.
- **Encryption in transit:** TLS termination is described as happening at the load balancer. Not verifiable without a running deployment.
- **DB least privilege:** The app uses a single `estate_user` for all operations. No evidence of separate read-only accounts for reporting queries. **PARTIAL**.
- **Backups:** `docs/governance/BACKUP_STRATEGY.md` and `DISASTER_RECOVERY.md` describe backup procedures. No evidence that a restore has ever been tested. The DR doc lists a monthly restore test schedule but this is aspirational — no test records exist in the repo. **UNVERIFIABLE-HERE**.
- **Migrations:** 6 Alembic migration files exist (`001`–`006`). Alembic supports `downgrade` — reversibility depends on each migration's `downgrade()` implementation. Not individually audited. **PARTIAL**.

### 6. Frontend

**Status: PARTIAL**

- **CSP and security headers:** Next.js middleware (`src/middleware.ts`) sets CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `HSTS`, and `X-XSS-Protection` on all responses. **PASS** (code path verified).
- **CSP weakness:** The frontend CSP includes `'unsafe-inline'` and `'unsafe-eval'` in `script-src`. This significantly weakens XSS protection. **PARTIAL**.
- **Secrets in client bundle:** `NEXT_PUBLIC_API_URL` is the only public env var. No secrets are embedded. **PASS**.
- **Frontend tests:** Effectively zero — `--passWithNoTests` means CI passes with no test files. **FAIL** (F-16).
- **SRI for third-party assets:** No third-party CDN scripts detected in the Next.js config. **PASS**.

### 7. Logging, Monitoring, Alerting

**Status: PARTIAL**

- **Privileged action logging:** `AuditService` exists with the correct schema (user_id, action, resource_type, IP, request_id, before/after values). However, it is **not called** from auth endpoints. Login, logout, MFA operations, and token refresh are not audit-logged. **FAIL** (F-13).
- **Sensitive values in logs:** The request logging middleware logs method, path, status code, duration, and request_id only — no body content. Structured logging via `structlog`. No evidence of password/token logging. **PASS** (conditional — not run live in this environment).
- **Alerting rules:** `INCIDENT_RESPONSE.md` references Prometheus + Grafana, Wazuh, PagerDuty. None of these are present in `docker-compose.yml` or the Kubernetes manifests. These are aspirational/planned, not deployed. **UNVERIFIABLE-HERE**.

### 8. CI/CD & Release Process

**Status: PARTIAL**

- **Security gates block merges:** `security.yml` runs `bandit` and `pip-audit` but both use `|| true` — failures are reported but do not block. **FAIL** (F-14).
- **Tests block merges:** `ci.yml` runs pytest and ESLint without `|| true`. A test failure blocks the build. **PASS**.
- **Secret scanning:** TruffleHog is configured in `security.yml` with `continue-on-error: true` — it will not block a merge. **PARTIAL**.
- **Rollback procedure:** `docs/deployment.md` documents `kubectl rollout undo` and `alembic downgrade`. **PASS** (documented; not rehearsed — unverifiable).
- **Environment promotion:** CI builds on push to `main` or `develop`. Deploy job is gated on SSH secrets. No staging environment is defined — the path is dev → prod with no intermediate gate. **PARTIAL**.
- **Deploy job:** Currently a no-op (SSH secrets not configured). This is documented and intentional. **PASS** (for current state).

### 9. Test Coverage & Quality

**Status: PARTIAL**

- **Test suite passes:** Cannot run live (no Postgres/Redis in this environment). The README states "Auth suite: 5 passed." The test files cover: auth (login, register, invalid credentials), RBAC (token/permission checks), governance, maintenance, security endpoints, finance, repository layer, AI gateway. **UNVERIFIABLE-HERE** (live run).
- **Security-critical path coverage:** Auth and RBAC tests exist and are substantive. MFA flow tests: not found in `test_auth.py` — the MFA endpoints (`/mfa/setup`, `/mfa/verify`, `/mfa/login`, `/mfa/recover`) have no dedicated tests. **PARTIAL**.
- **Skipped/flaky tests:** No `pytest.mark.skip` or `.only` markers found in reviewed test files. **PASS** (in reviewed files).
- **Frontend coverage:** Zero. **FAIL** (F-16).

### 10. Operational Readiness

**Status: PARTIAL**

- **Health checks:** `/health` endpoint exists and is used in Docker and K8s probes. However, it returns `{"status": "healthy"}` unconditionally without checking DB or Redis connectivity. **PARTIAL** (F-19).
- **Resource limits:** Kubernetes manifests define CPU/memory requests and limits for backend (256Mi/512Mi, 250m/500m) and frontend (128Mi/256Mi, 100m/250m). Docker Compose has no resource limits. **PARTIAL**.
- **Incident response:** `INCIDENT_RESPONSE.md` exists with severity matrix, team contacts, and response procedures. Contacts are placeholder emails. No evidence of a rehearsed runbook. **PARTIAL**.
- **K8s port mismatch:** Frontend deployment probes port 3000; container runs on 4028. **FAIL** (F-07).

---

## DOCUMENTATION AUDIT

| Document | Exists | Accurate / Stale | Drift Details |
|----------|--------|-----------------|---------------|
| `docs/deployment.md` | ✅ | **Partially stale** | Clone URL references `Bryan-LABS/estate-manager` (wrong repo). Backup section describes a cron job but no automated backup is configured in compose or K8s. Rollback section references `kubectl rollout undo` but K8s is not production-ready. |
| `docs/governance/INCIDENT_RESPONSE.md` | ✅ | **Partially stale** | References Prometheus+Grafana, Wazuh, PagerDuty, ELK — none are deployed. Contact emails are placeholders. `scripts/disable_user.py` referenced in containment steps does not exist in the repo. |
| `docs/governance/DISASTER_RECOVERY.md` | ✅ | **Partially stale** | References Patroni for DB failover — not configured. `pg_wal_replay` command referenced is not a real PostgreSQL command (should be `pg_waldump` or WAL archive replay). `scripts/verify_db.py` does not exist. |
| `docs/governance/BACKUP_STRATEGY.md` | ✅ | **Unverified** | Describes backup schedule; no evidence of implementation or test records. |
| `docs/security/SECURITY_IMPLEMENTATION.md` | ✅ | **Partially stale** | Claims MFA is enforced for all privileged roles — partially true but has the gap documented in F-05. |
| `docs/standards/SECURITY_STANDARDS.md` | ✅ | **Accurate** | Describes standards; consistent with implemented patterns. |
| `docs/api.md` | ✅ | **Partially stale** | Not audited in detail; likely missing newer endpoints (gate, visitor, governance_module, security_module). |
| `README.md` | ✅ | **Accurate** | Status table is honest about what is and isn't working. |
| `backend/.env.example` | ✅ | **Stale** | Contains Pinecone vars (`PINECONE_API_KEY`, `PINECONE_ENVIRONMENT`, `PINECONE_INDEX`) — the RAG service uses Weaviate. Root `.env.example` is correct. |
| `docs/history/CHANGELOG.md` | ✅ | **Unverified** | Exists; not cross-checked against all commits in this audit. |
| Security Architecture Guide | ❌ Missing | — | No dedicated security architecture document found. `docs/security/SECURITY_IMPLEMENTATION.md` partially covers this. |
| Key & Secrets Management Guide | ❌ Missing | — | No dedicated secrets management guide. `backend/scripts/generate_keys.py` exists but is undocumented. |
| Threat Model | ❌ Missing | — | No threat model document found in `docs/`. |
| Developer Security Guide | ❌ Missing | — | `docs/standards/SECURITY_STANDARDS.md` partially covers this but is not a developer-facing guide. |
| Administrator Security Guide | ❌ Missing | — | Not found. |

---

## UNVERIFIABLE IN THIS ENVIRONMENT

| Item | What Would Be Needed |
|------|---------------------|
| Live test suite output | Running PostgreSQL 15 test DB + Redis instance; `pytest tests/ -v` |
| Frontend test output | `npm test` in `frontend/` |
| Actual HTTP response headers (CSP, HSTS) | Running backend + frontend; `curl -I http://localhost:8000` and `curl -I http://localhost:4028` |
| Token blacklist Redis fail-open behaviour under load | Running Redis instance; kill Redis mid-session and verify token acceptance |
| DB encryption at rest | Access to the PostgreSQL server config or cloud provider console |
| TLS in transit | Running deployment with TLS termination configured |
| Backup restore test | Running PostgreSQL instance + backup files |
| Alerting rules (brute force, impossible travel, privilege escalation) | Running Prometheus/Grafana/Wazuh stack — none deployed |
| Celery worker task security | Running Celery worker + Redis; inspect task queue for sensitive data exposure |
| MinIO TLS in production | Running MinIO instance with `MINIO_SECURE=true` |
| `pip-audit` / `npm audit` current results | Fresh install of dependencies in a clean environment |

---

## FINAL GO / NO-GO

**NO-GO.**

**5 Blocking findings remain open:**

1. **F-01** — Dev secrets committed to git in `.env.development` (tracked file)
2. **F-02** — `POST /security/gate/entry` is unauthenticated
3. **F-03** — `POST /gate/validate` is unauthenticated
4. **F-04** — Generic 500 handler leaks raw exception text to API clients
5. **F-05** — MFA enforcement gap: privileged users with `mfa_enabled=False` bypass MFA entirely
6. **F-06** — Docker build uses floating `>=` dependency ranges without a lock file (reproducibility and supply-chain risk)
7. **F-07** — Kubernetes frontend deployment probes wrong port (3000 vs 4028)

Items F-06 and F-07 are also marked Blocking because they would cause a production deployment to either be non-reproducible (F-06) or have a broken readiness probe causing the frontend pod to never become Ready (F-07).

The system is not ready to ship. Resolve all 7 Blocking findings, re-run the full test suite against a live Postgres instance, and conduct a second review pass before marking ready.
