# Backend

The backend is a FastAPI application. Its Python dependencies are pinned by
`requirements.lock.txt`; `pyproject.toml` also configures project tooling.

## Setup

Use Python 3.11 or newer, as required by `pyproject.toml`, then install the
project and development requirements:

```powershell
python -m pip install -r requirements.lock.txt -r requirements-dev.txt
```

Runtime settings are documented by `.env.example`. Keep real credentials in an
approved local secret store or untracked local environment file. Do not paste
secret values into commands, documentation, logs, or Git.

## Running the API

The application entry point is `app.main:app`. Start it only after the required
runtime services and environment settings have been reviewed:

```powershell
uvicorn app.main:app --reload
```

The OpenAPI pages are available at `/api/v1/docs` and `/api/v1/redoc` when the
API is running.

## Tests and database safety

The full backend suite uses database-backed fixtures. In this environment the
test database connection has not been verified as restricted and isolated;
database-backed pytest and coverage are therefore **not authorized or verified**.
Do not run the suite against the active estate database, a privileged role, or
an automatically selected database.

Before running database-backed tests, the owner must verify a dedicated
test-only database, a restricted login role, and a connection target that
cannot fall back to the runtime database. The required 80% coverage level has
not been demonstrated by a current full-suite report.

Once those safety checks are independently satisfied, the repository test
command is:

```powershell
python -m pytest tests/ -q
```

No test result is implied by listing the command above.

## Database schema

Alembic migrations live under `alembic/versions/`. Do not apply, downgrade, or
generate migrations as part of routine setup. Migration and import operations
require explicit approval and a verified backup/restore plan.

## Related code

- API routes: `app/api/v1/endpoints/`
- Database models and sessions: `app/models/` and `app/db/`
- Backend tests: `tests/`
- [Root project status](../README.md)
