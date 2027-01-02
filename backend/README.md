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

The full backend suite uses database-backed fixtures. The test fixture requires
`TEST_DATABASE_URL` to target the dedicated `test_estate_db` service through
the restricted `estate_test_runner` role. It does not fall back to
`DATABASE_URL`, SQLite, or an arbitrary host. Before running database-backed
tests, verify that the test service is disposable and that the configured role
has only the test-database privileges.

Compose initializes the restricted role only when creating a fresh test
database volume. Existing volumes are not changed by the initialization script;
have an owner review and provision the restricted role before using one.
Never point tests at `estate_db` or another persistent database.

For host-run tests, set `TEST_DATABASE_URL` in the test process to the local
test service on port `15433` (or `5433` when using only the base Compose file),
then run the suite. Do not put the password in source control or command
history. The required 80% coverage level has not been demonstrated by a
current full-suite report.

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

## Database role separation

Ordinary application traffic uses `DATABASE_URL` and the ordinary login role.
Cross-estate privileged operations require `SUPERADMIN_DATABASE_URL` and must
authenticate with a dedicated privileged PostgreSQL role. No privileged URL may
fall back to `DATABASE_URL`; a missing privileged URL must fail closed.

The migration graph contains RLS and audit-chain work under revisions
`020_merge_019_security_heads`, `021_role_based_rls`, and
`022_audit_chain_v2`. These revisions require disposable PostgreSQL migration
tests before deployment. Do not run upgrades or downgrades against production or
an unidentified database.

## Related code

- API routes: `app/api/v1/endpoints/`
- Database models and sessions: `app/models/` and `app/db/`
- Backend tests: `tests/`
- [Root project status](../README.md)
