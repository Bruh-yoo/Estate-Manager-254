# Estate Manager 254

Estate Manager 254 is a monorepo for an estate-management application. The
tracked application code includes a FastAPI backend, a Next.js web frontend,
database migrations, and supporting service modules. A mobile workspace and
several domain directories are scaffolds or partial implementations; see their
README files for current scope.

## Repository status

- The frontend and backend contain application code, but this README does not
  claim that every route or workflow has been validated end to end.
- The full database-backed backend suite and the required 80% coverage level
  are not currently verified.
- The local test database has not been verified as restricted and isolated.
  Do not run database-backed tests until its target and privileges are proven
  safe.
- SilverBirch data import/provisioning is on hold. Do not run
  `make provision-silverbirch`, seed scripts, imports, or migrations until the
  data mapping, owner approvals, test isolation, and backup/restore gates are
  satisfied.
- Historical audit and completion reports are snapshots, not current
  verification results. See [historical reports](docs/history/README.md).
- Security/database remediation is in progress on `rebuild/clean-env`. Do not
  deploy or migrate until the partial role, audit-chain, and migration changes
  in [the handoff report](HANDOFF_SECURITY_DATABASE_REMEDIATION.md) are reviewed
  and independently tested.
- The migration graph currently has one final head at
  `022_audit_chain_v2`, but database migration execution remains blocked.

## Technology

| Area | Source of truth |
|---|---|
| Web frontend | `frontend/package.json` and `frontend/` |
| Backend API | `backend/pyproject.toml`, requirements files, and `backend/app/` |
| Database schema | Alembic files under `backend/alembic/` |
| Local services | `docker-compose.yml` and the root `Makefile` |
| Mobile workspace | `mobile/package.json` and `mobile/` |

Use the manifests in those locations for exact versions and available commands.

## Development entry points

For frontend-only work:

```powershell
cd frontend
npm install
npm run dev
```

The development server uses port `4028`. Frontend commands are listed in
[frontend/README.md](frontend/README.md).

Backend setup and testing are documented in [backend/README.md](backend/README.md).
Do not point tests at the estate database or an unverified database role.

The root `make up` target starts the Compose stack and may start database or
other stateful services. Review the Compose configuration and obtain the
required operational approval before starting services. Do not use database
reset, volume deletion, or provisioning commands as setup steps.

## Project areas

- [Backend](backend/README.md) and [frontend](frontend/README.md): primary
  application workspaces.
- [Mobile](mobile/README.md): prototype/scaffold; device flows are not verified.
- [AI agents](ai/agents/README.md) and [AI services](ai/services/README.md):
  modules whose external integrations require separate validation.
- [Excel import](excel/README.md): parsing and API code exists; estate imports
  remain gated.
- [Scripts](scripts/README.md): operational scripts; inspect and approve before
  running any script that changes data or infrastructure.
- Other domain and infrastructure directories document whether they contain
  implementation or only placeholders.

## Documentation

- [Architecture overview](docs/architecture.md)
- [API overview](docs/api.md)
- [Deployment guide](docs/deployment.md) — documentation, not proof of a
  deployed environment.
- [SilverBirch setup notes](docs/SILVERBIRCH_SETUP.md) — not authorization to
  provision or import data.
- [Backend setup and test safety](backend/README.md)
- [Database migration workflow](database/migrations/README.md)
- [Frontend setup](frontend/README.md)
- [Security policy](SECURITY.md)
- [Contribution guide](CONTRIBUTING.md)

## License

MIT — see [LICENSE](LICENSE).
