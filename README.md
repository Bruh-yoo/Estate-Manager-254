# Estate Manager

Enterprise estate management for Kenyan gated communities. Monorepo with a FastAPI backend, Next.js frontend, and optional mobile/PWA scaffold.

**Current Phase 1 tenant:** [SilverBirch Estate](docs/SILVERBIRCH_SETUP.md) — branding, staff seed accounts, Excel plot-owner logins, RBAC portals, and live estate-manager dashboard KPIs.

## Stack

| Layer | Tech |
|-------|------|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS (port `4028`) |
| Backend | FastAPI, SQLAlchemy async, Alembic, PostgreSQL |
| Jobs | Celery worker + beat, Redis |
| AI | EstateGPT and specialist agents (Weaviate-backed RAG) |
| Ops | Docker Compose, Makefile targets |

## Quick start

1. Copy `.env.example` to `.env`; generate unique secrets locally and fill all required values. The checked-in examples leave credentials blank.
2. Start the local Compose stack with `docker compose -p estate-rebuild up --pull always -d`.
3. Check `http://localhost:8000/ready` and `http://localhost:4028`.

The backend and database publish on loopback only. The app database is `estate_db` on host port 5434; tests must use the separate `postgres-test` service and `test_estate_db` on host port 15433.

Copy `.env.example` / `frontend/.env.local.example` and set secrets before running outside Compose. Backend install path used by CI/Docker:

```bash
pip install -r backend/requirements.lock.txt -r backend/requirements-dev.txt
```

## SilverBirch tenant

Provisioning is state-changing: the pipeline can migrate, seed accounts, import Excel data, backfill accounts, and export local credential material. Review the target database and each script before running; do not use the pipeline as a test command. See **[docs/SILVERBIRCH_SETUP.md](docs/SILVERBIRCH_SETUP.md)** for guarded seed steps.

Staff seed creation requires `SEED_DEFAULT_PASSWORD` to be set in the operator's shell. The script refuses to run when it is absent or blank and does not print it. Excel member credentials use `EXCEL_MEMBER_DEFAULT_PASSWORD`. The generated pack under `SilverBirch_accounts/` is gitignored; do not commit it.

### Roles (RBAC)

| Role | Home portal |
|------|-------------|
| `admin` | Estate manager dashboard |
| `finance` | Financial management |
| `board` | Board portal |
| `security` | Security portal |
| `member` | Member portal (includes `plot.*@silverbirch.estate` owners) |

API enforces JWT roles + DB permissions; the UI uses middleware, Sidebar, and `RequireRole`. Privileged API access requires the `mfa_auth` claim plus a server-side verified token JTI.

## What’s in place

- **Auth / tenancy** — JWT + cookie session, estate-scoped data, privileged MFA enforcement with server-side token-state validation
- **Excel estate workbook** — import consolidated contrib status into plots, members, zones, contributions; formula text stored for audit
- **Dashboard** — live KPIs from `GET /api/v1/dashboard/kpis` (inventory, residency, arrears, work orders, visitors)
- **Finance** — contributions, payments, QuickBooks wiring
- **Governance / security / AI** — board flows, SOC surfaces, EstateGPT agents

The local DB reports `019_audit_log_missing_columns`, but migration 019 remains untracked and must be reviewed before release.

## Push-preparation status

Branch `rebuild/clean-env` push-preparation checks: 26 focused backend PostgreSQL tests passed on `test_estate_db`; all 59 frontend tests passed; frontend type-check, production build, full workspace lint, and Python compile checks passed. This is not the full backend suite or CI. No image build, fresh-database migration, production UAT, commit, or push was run. Migration 019 remains untracked; RLS for `users` and `maintenance_requests`, full schema parity, audit/logout policy, and full CI/CD remain open. Never use `estate_db` for tests.

## Makefile

```text
make up                    # Start Compose services
make down                  # Stop services
make logs                  # Follow logs
make verify                # Health checks (API, Redis, Celery)
make rebuild               # stops/recreates containers; review before use; preserves named volumes unless configured otherwise
make provision-silverbirch # Runs migration/seed/import/backfill/export; inspect target and DB first
```

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/SILVERBIRCH_SETUP.md](docs/SILVERBIRCH_SETUP.md) | Phase 1 tenant setup and provision |
| [docs/architecture.md](docs/architecture.md) | System architecture |
| [docs/api.md](docs/api.md) | API overview |
| [docs/deployment.md](docs/deployment.md) | Deployment |
| [backend/README.md](backend/README.md) | Backend install & tests |
| [database/migrations/README.md](database/migrations/README.md) | Migration workflow and safety |
| [frontend/README.md](frontend/README.md) | Frontend install & runtime |
| [SECURITY.md](SECURITY.md) | Security policy |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guide |

Historical audit / release reports live under `docs/` and the repo root (e.g. `docs/FINAL_RELEASE_ACCEPTANCE_REPORT.md`). Treat dated pass rates there as snapshots, not live CI status.

## License

MIT — see [LICENSE](LICENSE).
