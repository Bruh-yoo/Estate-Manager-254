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

```bash
# Infra + API (see docker-compose.yml)
make up
make verify

# Frontend
cd frontend && npm install && npm run dev
# → http://localhost:4028
```

Copy `.env.example` / `frontend/.env.local.example` and set secrets before running outside Compose. Backend install path used by CI/Docker:

```bash
pip install -r backend/requirements.lock.txt -r backend/requirements-dev.txt
```

## SilverBirch tenant

One-shot migrate → seed → Excel import → plot-member backfill → local credential export:

```bash
make provision-silverbirch
# or: cd backend && python3 scripts/provision_silverbirch_backend.py
```

Details (roles, Excel occupancy rules, finance settings, APIs): **[docs/SILVERBIRCH_SETUP.md](docs/SILVERBIRCH_SETUP.md)**.

Staff and plot-owner passwords come from env (`SEED_DEFAULT_PASSWORD`, `EXCEL_MEMBER_DEFAULT_PASSWORD`). The generated pack under `SilverBirch_accounts/` is **gitignored** — do not commit it.

### Roles (RBAC)

| Role | Home portal |
|------|-------------|
| `admin` | Estate manager dashboard |
| `finance` | Financial management |
| `board` | Board portal |
| `security` | Security portal |
| `member` | Member portal (includes `plot.*@silverbirch.estate` owners) |

API enforces JWT roles + DB permissions; the UI uses middleware, Sidebar, and `RequireRole`. After login, users land on their role home.

## What’s in place

- **Auth / tenancy** — JWT + cookie session, estate-scoped data, MFA for privileged roles (skippable locally via `SKIP_PRIVILEGED_MFA_ENROLLMENT`)
- **Excel estate workbook** — import consolidated contrib status into plots, members, zones, contributions; formula text stored for audit
- **Dashboard** — live KPIs from `GET /api/v1/dashboard/kpis` (inventory, residency, arrears, work orders, visitors)
- **Finance** — contributions, payments, QuickBooks wiring
- **Governance / security / AI** — board flows, SOC surfaces, EstateGPT agents

Migrations through `013_rbac_role_permissions` (zones, plot zone, RBAC permissions).

## Makefile

```text
make up                    # Start Compose services
make down                  # Stop services
make logs                  # Follow logs
make verify                # Health checks (API, Redis, Celery)
make rebuild               # down → build → up → verify
make provision-silverbirch # Seed SilverBirch + Excel members (local only)
```

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/SILVERBIRCH_SETUP.md](docs/SILVERBIRCH_SETUP.md) | Phase 1 tenant setup and provision |
| [docs/architecture.md](docs/architecture.md) | System architecture |
| [docs/api.md](docs/api.md) | API overview |
| [docs/deployment.md](docs/deployment.md) | Deployment |
| [backend/README.md](backend/README.md) | Backend install & tests |
| [frontend/README.md](frontend/README.md) | Frontend install & runtime |
| [SECURITY.md](SECURITY.md) | Security policy |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guide |

Historical audit / release reports live under `docs/` and the repo root (e.g. `docs/FINAL_RELEASE_ACCEPTANCE_REPORT.md`). Treat dated pass rates there as snapshots, not live CI status.

## License

MIT — see [LICENSE](LICENSE).
