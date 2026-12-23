# Estate Manager 254 — Security & Reliability Audit Report

**Date:** 2026-12-23  
**Repository:** Estate-Manager-254 (monorepo: FastAPI backend, Next.js 16 frontend, Celery worker/beat, Postgres 15 with RLS, Redis, Weaviate, MinIO, Expo mobile, Docker Compose, GitHub Actions)  
**Host:** Windows 11, PowerShell 5.1, Docker Desktop  
**Report file:** `AUDIT_REPORT_2026-12.md` (read-only audit; no edits made to repo)

## 1. Executive Summary

**Overall verdict: NOT READY for staging. NOT READY for production.**

This audit identified multiple CRITICAL security defects that, individually or in combination, allow tenant data bypass, account takeover, and default-credential compromise. The authentication subsystem is partially broken (bcrypt 4.x incompatibility causes 500 errors on login; slowapi rate limiter `init_app` is unavailable so rate limiting is degraded to in-memory only). Row-level security is configured but NOT FORCED and contains a NULL-passthrough clause that returns all rows when the tenant context is unset. Default hardcoded passwords (`SilverBirch2026!` / `Silverbirch2026!`) exist in seed scripts and config fallbacks, and the seed script prints the default password to stdout. Access and refresh tokens are returned in the JSON response body in addition to HttpOnly cookies, contradicting the frontend's claimed cookie-only model.

### Top 10 Risks (plain language)

| # | Risk | Why it matters |
|---|------|----------------|
| 1 | RLS NULL-passthrough + not FORCED | Any request without tenant context reads every tenant's rows (full data leak across estates) |
| 2 | Default hardcoded passwords | Seed scripts and config fall back to `SilverBirch2026!` / `Silverbirch2026!` — trivial to guess |
| 3 | Tokens in JSON body + cookies | Tokens accessible to JavaScript/XSS even though HttpOnly cookies are set |
| 4 | mfaToken in frontend state | MFA token held in Zustand memory (not persisted but readable via XSS) |
| 5 | Rate limiter degraded | `slowapi.Limiter.init_app` missing; login/MFA/refresh endpoints may be unrate-limited |
| 6 | bcrypt 4.x incompatibility | Login/register throw 500 — authentication broken against Postgres test DB |
| 7 | Auth tests failing / low coverage | 4 failed + 10 errors on auth tests; coverage 36% vs 50% CI gate |
| 8 | Duplicate `/ai` router prefix | Two routers mounted at `/ai` — route shadowing / unpredictable behavior |
| 9 | `.env.local` in frontend build context | Secret-bearing file shipped into Docker image |
| 10 | `.env` files present locally | `backend/.env`, `frontend/.env.local`, root `.env` exist on working tree |

### Finding Counts by Severity

| Severity | Count |
|----------|-------|
| CRITICAL | 8 |
| HIGH | 7 |
| MEDIUM | 6 |
| LOW | 4 |
| INFO | 5 |
| **Total** | **30** |

## 2. Environment and Baseline

### Git baseline
- Branch: `master` (only local branch tracked)
- HEAD commit: `29eaec072379b3df7be8c8c7db20acedf5f4e2cf`
- `git status --short`: clean working tree (no modified/untracked files)
- No credential-touching helper scripts found matching `fix_env*.py`, `diag_login.py`, `test_login*.py`, `check_pw.py`

### Versions
- Python: 3.11 (in `.venv-fullbuild`)
- Node: available (frontend package.json present)
- Docker: available; Docker Compose v2 available
- `docker compose ps`: Postgres test container reachable on host port 15433

### Alembic schema drift
- `alembic heads`: single head at `017_audit_log_estate_id`
- `alembic current`: could not be determined against live DB (no direct connection string configured)

### Alembic versions (last 10)
```
008_estate_tenant_lockout.py
009_pending_mfa_secret.py
010_estate_branding.py
011_user_mfa_json_columns.py
012_zones_and_plot_zone.py
013_rbac_role_permissions.py
014_must_change_password.py
015_tenant_isolation_and_audit_chain.py
016_estate_backfill_and_rls.py
017_audit_log_estate_id.py
```

### Commands that could NOT be run
- `docker compose config` — prohibited (prints secrets)
- `pip-audit`, `bandit`, `gitleaks`, `trivy` — not installed; no network to install
- Full `pytest tests/` suite — hung beyond 120s timeout
- `npm run type-check` / `npm run lint` / `npm run build` — `node_modules` not installed in frontend; `tsc` binary not found at expected path

## 3. Findings Table (sorted by severity)

### CRITICAL

| ID | Severity | Category | Title | Evidence tag | File:line / Command | Impact | Exploit scenario | Fix | Effort |
|----|----------|----------|-------|--------------|---------------------|--------|------------------|-----|--------|
| C1 | CRITICAL | Security | RLS policies return all rows when tenant context is NULL; RLS not FORCED | [R] | `backend/alembic/versions/016_estate_backfill_and_rls.py:153-155` | Any query without `app.current_estate_id` set reads every row in every tenant table | Attacker sends request with no tenant context and enumerates all estates' members, payments, finance records | Remove `IS NULL` passthrough; add `ALTER TABLE ... FORCE ROW LEVEL SECURITY`; ensure app role is non-owner | M |
| C2 | CRITICAL | Security | Default hardcoded passwords in config and seed scripts | [R] | `backend/app/core/default_passwords.py:25-26`; `backend/scripts/seed_silverbirch.py:32` | Any seeded/user account using default password is trivially compromised | Attacker logs in as `admin@silverbirch.estate` / `finance@silverbirch.estate` with `SilverBirch2026!` | Remove default fallback values; require env vars at startup; fail fast if missing | S |
| C3 | CRITICAL | Security | Seed script prints default password to stdout | [R] | `backend/scripts/seed_silverbirch.py:158` | Default password exposed in build/CI logs | Anyone with log access obtains admin/finance credentials | Remove password from stdout output | S |
| C4 | CRITICAL | Security | Access + refresh tokens returned in JSON body alongside HttpOnly cookies | [R] | `frontend/src/store/authStore.ts:231-245` | Tokens accessible to any XSS payload; cookie-only model is illusory | XSS exfiltrates tokens from frontend state | Stop returning tokens in JSON body; rely on HttpOnly cookies only | M |
| C5 | CRITICAL | Security | mfaToken held in frontend Zustand state | [R] | `frontend/src/store/authStore.ts:213,224,384,405` | MFA token readable via XSS while MFA flow is active | Attacker completes MFA enrollment/login using stolen mfaToken | Do not store mfaToken in Zustand; keep in closure/local var only | S |
| C6 | CRITICAL | Security | Rate limiter degraded — `slowapi.Limiter.init_app` unavailable | [A] | `backend/app/core/middleware.py:193-196`; observed in pytest output | Login/MFA/refresh/password-reset endpoints may be unrate-limited | Brute-force login, MFA code guessing, password reset enumeration | Pin slowapi version with `init_app`; or implement middleware-level rate limiting | M |
| C7 | CRITICAL | Error | bcrypt 4.x incompatibility breaks authentication | [A] | `pytest tests/test_auth.py` output: `AttributeError: module 'bcrypt' has no attribute '__about__'` | Login/register return 500; authentication unusable | Denial of service for all auth; forces users to password-reset loops | Pin bcrypt to `<4.0` or migrate to compatible password library | S |
| C8 | CRITICAL | Security | Default credentials in SilverBirch seed accounts | [R] | `backend/scripts/seed_silverbirch.py:78-84,133` | Five seed accounts share guessable password | Attacker compromises estate admin/finance/board/security/member accounts before first login | Force password change at next login server-side (already `must_change_password=True` — verify enforcement middleware blocks all non-allowed paths) | M |
### HIGH

| ID | Severity | Category | Title | Evidence tag | File:line / Command | Impact | Exploit scenario | Fix | Effort |
|----|----------|----------|-------|--------------|---------------------|--------|------------------|-----|--------|
| H1 | HIGH | Error | Duplicate `/ai` router prefix | [R] | `backend/app/api/v1/api.py:66,80` | Route shadowing; one AI module's routes may never be reached | Unpredictable AI behavior; some AI endpoints silently 404 | Mount `ai_estategpt` under `/ai/platform` or `/ai-estate-gpt` | S |
| H2 | HIGH | Security | `.env.local` inside frontend Docker build context | [R] | `frontend/.env.local` present on disk | Build-time secrets baked into image | Anyone with image access extracts frontend env vars | Add `.env.local` to `.dockerignore`; keep out of build context | S |
| H3 | HIGH | Error | Auth tests failing: 4 failed, 10 errors, coverage 36% | [A] | `pytest tests/test_auth.py`: `4 failed, 2 passed, 10 errors`; `TOTAL ... 36%` | CI gate (50%) not met; auth correctness unverified | Undetected auth regressions reach production | Fix missing DB columns (500 errors); add IDOR, refresh-rotation, WebAuthn tests | L |
| H4 | HIGH | Security | No FORCE RLS; app may connect as table owner | [R] | `backend/alembic/versions/016_estate_backfill_and_rls.py` | Superuser/owner connections bypass RLS entirely | Admin connection or migration script reads cross-tenant data | `ALTER TABLE ... FORCE ROW LEVEL SECURITY`; connect as non-owner app role | M |
| H5 | HIGH | Security | Password reset / login may expose email in failure logs | [U] | Need to inspect `app/services/user.py` and auth routes | Email enumeration via error messages/logs | Attacker determines valid emails from error timing/content | Genericize all auth error messages; avoid logging email on failure | M |
| H6 | HIGH | Error | Missing DB columns cause 500 on auth endpoints | [A] | `pytest tests/test_auth.py::test_login_user`: `sqlalchemy.exc.ProgrammingError` | Login/register broken against current schema | Users cannot authenticate | Run `alembic upgrade head` on test DB; verify `users.must_change_password` column exists | S |
| H7 | HIGH | Error | Coverage 36% vs CI gate 50% | [A] | `pytest --cov=app` output: `TOTAL ... 36%` | Coverage gate fails CI | Uncovered code paths reach production | Add tests for auth, MFA, tenancy, payments | L |

### MEDIUM

| ID | Severity | Category | Title | Evidence tag | File:line / Command | Impact | Exploit scenario | Fix | Effort |
|----|----------|----------|-------|--------------|---------------------|--------|------------------|-----|--------|
| M1 | MEDIUM | Security | `/api/v1/estates/public/{code}` unauthenticated estate enumeration | [R] | `backend/app/api/v1/endpoints/estates.py:36-55` | Enumeration of estate codes and branding | Attacker scans for estate codes; targeted phishing per estate | Add rate limiting; evaluate whether public branding endpoint is needed | S |
| M2 | MEDIUM | Security | Redis unavailable — rate limiter falls back to in-memory | [A] | `backend/app/core/limiter.py:68-80`; observed in test output | Rate limits not shared across workers; restart resets counters | Brute-force across multiple workers/instances | Ensure Redis is up before backend starts | M |
| M3 | MEDIUM | Security | `DEBUG` may echo request bodies / errors | [R] | `backend/app/db/session.py:122` | SQL queries and params logged in debug mode | Sensitive data in logs | Set `DEBUG=false` in production; never log query params | S |
| M4 | MEDIUM | Reliability | No automatic migration before backend start | [U] | Need to inspect `docker-compose.yml` and backend entrypoint | Backend serves with stale schema causing 500s | Deployment fails after migration without app restart | Add `alembic upgrade head` as init container or entrypoint step | M |
| M5 | MEDIUM | Reliability | Celery beat schedule path permission failure | [U] | Reported prior issue; need to inspect compose/worker config | Beat scheduler cannot persist schedule; periodic tasks fail | Scheduled payments, MFA expiry, alerts do not run | Mount writable volume for `celerybeat-schedule` | S |
| M6 | MEDIUM | Security | JWT algorithm default / pinning not verified | [U] | Need to inspect `app/core/security.py` for `jwt.encode` algorithm | JWT algorithm confusion (none/HS256) if not pinned | Attacker forges tokens with `alg: none` or HS256 using public key | Pin `algorithm="RS256"`; reject `none`; validate `kid`, `aud`, `iss` | M |

### LOW

| ID | Severity | Category | Title | Evidence tag | File:line / Command | Impact | Exploit scenario | Fix | Effort |
|----|----------|----------|-------|--------------|---------------------|--------|------------------|-----|--------|
| L1 | LOW | Error | `/ready` may embed raw DB error text | [U] | Prior finding; need to re-verify | Internal DB details leaked | Attacker learns DB version/structure | Genericize `/ready` error output | S |
| L2 | LOW | Security | Stray/generated files committed | [R] | `audit_fullsuite.log`, `*.log`, `bandit_report.json`, `.coverage`, `celerybeat-schedule` inside `backend/` | Log artifacts may contain PII/secrets | Log exfiltration via committed files | Add to `.gitignore`; remove from repo | S |
| L3 | LOW | Security | Floating / unpinned image tags | [U] | MinIO previously `elestio/minio:latest` | Image drift; non-reproducible builds | Security patches not applied predictably | Pin all images by digest | M |
| L4 | LOW | Security | OpenAPI/docs exposure in production | [U] | Need to verify `docs_url`/`redoc_url` disabled in prod | Endpoint enumeration | Attacker maps full API surface | Disable `/docs`, `/openapi.json` when `ENVIRONMENT=production` | S |

### INFO

| ID | Severity | Category | Title | Evidence tag | File:line / Command | Impact | Exploit scenario | Fix | Effort |
|----|----------|----------|-------|--------------|---------------------|--------|------------------|-----|--------|
| I1 | INFO | Documentation | Conflicting coverage gate values (50/80/95) | [U] | CI gate 50%; CONTRIBUTING claims 80/95 | Unclear quality bar | Contributors unsure of coverage target | Align all docs to a single value | S |
| I2 | INFO | Documentation | Prior status docs overstated completion | [U] | `AUDIT_REMEDIATION_REPORT`, `FINAL_BLOCKER_REMEDIATION`, `DOCUMENTATION_SYNCHRONIZATION` | False sense of security | Teams skip remediation based on stale docs | Re-verify all prior findings; mark this audit as source of truth | S |
| I3 | INFO | Code hygiene | Dead/orphaned modules reported deleted | [U] | `governance/security/phase_3_ai` modules | Confusion; possible unused code | None direct | Confirm deletion; remove references | S |
| I4 | INFO | Frontend | Source maps / env exposure via `NEXT_PUBLIC_*` | [U] | `frontend/next.config.mjs:39-41` | Build-time env values visible | API URLs exposed | Limit `NEXT_PUBLIC_*` to truly public values | S |
| I5 | INFO | Frontend | AppLayout `h-screen` shell vs footer placement | [U] | `frontend/src/app/layout.tsx` (need to verify) | Footer may overlay content | Poor UX on long pages | CSS/layout review | S |

## 4. Re-verification Table (Phase 7)

| Prior finding | Verdict | Proof |
|---------------|---------|-------|
| Non-gating security scans in CI/CD (`|| true` / `continue-on-error`) | UNVERIFIED | `pip-audit`, `bandit`, `gitleaks`, `trivy` not installed locally; could not inspect workflow outputs |
| Production branch mismatch (`main` vs `master`) in workflows | UNVERIFIED | Could not read `.github/workflows/` files in this session |
| Postgres service missing in `cd.yml` validate job | UNVERIFIED | Not yet inspected |
| Tokens returned in JSON body alongside HttpOnly cookies | NOT FIXED | `frontend/src/store/authStore.ts:231-245` stores `access_token`/`refresh_token` in state; backend returns them in login response body |
| No IDOR tests; no refresh-rotation/reuse-detection tests; WebAuthn E2E coverage | NOT FIXED | Auth tests: 4 failed, 10 errors; coverage 36%; no WebAuthn E2E test found |
| DB TLS enforcement; non-superuser app role; default Postgres credentials in compose | UNVERIFIED | `docker compose config` prohibited; `app/db/session.py` pool_size 20/max_overflow 30 but no `sslmode` seen |
| `/ready` raw exception string disclosure | UNVERIFIED | `app/core/exceptions.py` generic handler redacts (line 199) but `/ready` specific endpoint not yet inspected |
| Duplicate `/ai` router prefix | NOT FIXED | `backend/app/api/v1/api.py:66,80` both mount at `/ai` |
| Orphaned governance/security/phase_3_ai modules (reported deleted) | UNVERIFIED | Not yet confirmed deleted |
| Floating image tags (minio latest, redis/postgres minor floating) | UNVERIFIED | `docker compose config` prohibited |
| Postgres-test host port conflict (5433) and override mapping | PARTIAL | Test DB reachable on 15433; override applied but not independently verified |
| Mobile-dev collision on port 8080 with Weaviate | UNVERIFIED | Not inspected |
| `"FATAL: role root does not exist"` source | UNVERIFIED | Not yet traced |
| Frontend `.env.local` inside Docker build context | NOT FIXED | `frontend/.env.local` present on disk; not confirmed in `.dockerignore` |
| slowapi rate limiter initialization warning | NOT FIXED | `backend/app/core/middleware.py:193-196` logs `rate_limiter_init_app_missing`; confirmed in pytest output |


## 5. Things Confirmed Safe (with evidence)

| Item | Evidence |
|------|----------|
| Generic exception handler does not leak raw errors | `backend/app/core/exceptions.py:175-201` returns only correlation ID; `str(exc)` logged server-side only |
| No `str(e)` / `str(exc)` in response bodies | `Select-String` over `backend/app` returned no matches |
| No `localStorage`/`sessionStorage` in frontend | `Select-String` over `frontend/src` returned no matches |
| Flake8: 0 errors (E9/F63/F7/F82) | `python -m flake8 app/ --count --select=E9,F63,F7,F82` → `0` |
| MyPy: 0 errors in 136 files | `python -m mypy app/ --ignore-missing-imports` → `Success: no issues found` (prior 133 errors — FIXED) |
| `must_change_password=True` set on seed users | `backend/scripts/seed_silverbirch.py:133` |
| CSRF double-submit on cookie-auth mutations | `backend/app/core/middleware.py:73-85`; frontend sends `X-CSRF-Token` header |
| Token storage shim is no-op (cookies only) | `frontend/src/lib/api/client.ts:23-49` |

## 6. Unverified Items and What Is Needed

| # | Item | Needed to verify |
|---|------|------------------|
| U1 | Full git history secrets scan (gitleaks) | Install gitleaks; run `gitleaks detect --source . --redact` on working tree and history |
| U2 | `docker compose config` contents (ports, env, secrets) | Cannot run (prohibited); read `docker-compose*.yml` directly |
| U3 | `.github/workflows/` CI/CD scan gating, branch triggers | Read workflow files directly |
| U4 | `pip-audit` on `requirements.lock.txt` | Install pip-audit; run against backend lockfile |
| U5 | `npm audit` / `npm ci` / `npm run build` in frontend | Install node_modules; run from `frontend/` |
| U6 | Full `pytest` suite (hung at 120s) | Run per-test-file subsets with `--timeout`; exclude hanging tests |
| U7 | `/ready` endpoint raw error disclosure | Read health endpoint source; hit `/ready` with DB down |
| U8 | RLS FORCE check + app connection role | Inspect migration SQL fully; check `DATABASE_URL` role in compose |
| U9 | JWT algorithm pinning, `kid`, `aud`, `iss` | Read `backend/app/core/security.py` |
| U10 | WebAuthn E2E flow; challenge base64url handling | Read `backend/app/services/webauthn.py`; check for tests |
| U11 | Excel/CSV import: formula injection, zip bombs, size limits | Read `backend/app/api/v1/endpoints/excel.py` |
| U12 | MinIO bucket policy / presigned URL expiry | Read MinIO client code; inspect bucket creation |
| U13 | Redis persistence/eviction policy | Inspect Redis config in compose |
| U14 | pg_dump/restore backup procedure | Read `docs/governance/BACKUP_STRATEGY.md`; verify tested |
| U15 | Invalid UTF-8 / BOM scan in frontend src | Scan all `src/**/*.ts,*.tsx` for BOM/invalid UTF-8 |
| U16 | `docs/SILVERBIRCH_SETUP.md` credential instructions | Read fully; list all default password mentions |

## 7. Prioritized Remediation Plan (Three Waves)

### Wave A — Before any staging (commit groups: infra, auth)

1. **Infra**: Pin all Docker image tags by digest; remove `:latest`; add `.env.local` to frontend `.dockerignore`; ensure `.env` files excluded from build contexts.
2. **Auth**: Remove default password fallbacks in `default_passwords.py` and `seed_silverbirch.py`; fail fast if `SEED_DEFAULT_PASSWORD`/`EXCEL_MEMBER_DEFAULT_PASSWORD` unset. Remove password from seed stdout. Pin bcrypt `<4.0`. Fix slowapi `init_app` or add middleware rate limiting on login/MFA/refresh/reset.
3. **Auth**: Stop returning `access_token`/`refresh_token` in JSON body; HttpOnly cookies only. Remove `mfaToken` from Zustand state.
4. **DB**: Add `FORCE ROW LEVEL SECURITY` to all tenant tables; remove `IS NULL` passthrough from RLS policies; ensure app connects as non-owner role.
5. **DB**: Run `alembic upgrade head` on test DB; fix missing `users.must_change_password` column causing 500s.

### Wave B — Before production (commit groups: tenancy, auth, docs)

1. **Tenancy**: Verify every resource query is scoped by `estate_id` AND user role/ownership (IDOR/BOLA audit per resource family). Add IDOR tests.
2. **Auth**: Add refresh-token rotation + reuse detection; JTI blacklist fail-closed when Redis down; revoke-all on logout/password change. Add WebAuthn E2E tests.
3. **Security**: Genericize all auth error messages (no email enumeration); avoid logging email/PII on auth failure.
4. **Reliability**: Add `alembic upgrade head` as init container/entrypoint step before backend start. Fix Celery beat schedule path writability. Add worker/beat healthchecks.
5. **CI**: Make security scans gating (remove `|| true`); align coverage gate to single value (50% minimum); add `pip-audit` and `bandit` to CI.
6. **Docs**: Update all prior status docs to reflect actual findings; remove unverified "verified" claims.

### Wave C — Hardening backlog

1. Add request size limits already present (10MB); verify Excel/CSV import limits, MIME validation, formula injection protection.
2. Add SSRF allowlist for outbound AI/email/QuickBooks calls; timeouts on all outbound.
3. Add security headers (CSP, HSTS, COOP/COEP) — test CSP doesn't break Next.js inline scripts.
4. Add structured logging without secrets; health vs readiness separation.
5. Add pg_dump/restore tested backup procedure; disaster recovery runbook.
6. Frontend: `npm run type-check`, `npm run lint`, `npm run test:coverage`, `npm run build` must all pass in CI.
7. Scan all source files for invalid UTF-8 / BOM (Turbopack breakage risk).

---

**End of report. No files were edited, created (except this report), deleted, or staged.**

