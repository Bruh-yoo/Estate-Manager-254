# Estate Manager Backend

FastAPI backend for the Estate Manager platform.

## Verification status

Push-preparation verification on `rebuild/clean-env`: 26 focused backend tests passed against PostgreSQL `test_estate_db`; Python compile checks passed. This is not the full backend suite or CI result. Migration 019 remains untracked; RLS for `users` and `maintenance_requests`, full schema parity, complete CI/CD, and production UAT remain unverified. Never test against `estate_db`.

## Features

- JWT-based authentication with refresh tokens
- Role-Based Access Control (RBAC)
- PostgreSQL database with SQLAlchemy async ORM
- Redis caching
- Celery task queue
- M-PESA payment integration
- QuickBooks integration
- AI-powered features

## Development

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+

### Installation

```bash
# Install dependencies (canonical pinned install used by CI and Docker)
pip install -r requirements.lock.txt -r requirements-dev.txt

# Set unique local secrets in your shell; do not paste them into chat or commit them.
$env:SECRET_KEY = Read-Host 'Local SECRET_KEY (32+ characters)'
$env:JWT_PRIVATE_KEY = Get-Content -Raw '<private-key-path>'
$env:JWT_PUBLIC_KEY = Get-Content -Raw '<public-key-path>'
$env:DATABASE_URL = 'postgresql+asyncpg://test_user:<test-password>@localhost:15433/test_estate_db'
$env:REDIS_URL = 'redis://localhost:6380'
$env:ENVIRONMENT = 'development'
$env:DEBUG = 'true'

# Start the development server
uvicorn app.main:app --reload
```

> Note: `pyproject.toml` and `poetry.lock` are present for tooling compatibility.
> The canonical install path used by CI and Docker is `pip install -r requirements.lock.txt -r requirements-dev.txt`.

### Testing

```bash
# Confirm the test service/database first; never point tests at estate_db.
docker compose -p estate-rebuild exec -T postgres-test psql -U test_user -d test_estate_db -c 'SELECT current_database(), current_user;'
$env:DATABASE_URL = 'postgresql+asyncpg://test_user:<test-password>@localhost:15433/test_estate_db'
pip install -r requirements.lock.txt -r requirements-dev.txt
python -m pytest tests/ -q

# Run tests with coverage against the same test database
python -m pytest --cov=app --cov-report=html
```

### Local PostgreSQL Test Database

Backend tests must explicitly target the dedicated `postgres-test` service and `test_estate_db` on host port 15433. The fixture rejects any PostgreSQL database other than `test_estate_db`; never point tests at the application database.

SQLite is not an approved substitute for push-readiness tests. Do not set `PYTEST_ALLOW_SQLITE=1` in CI or push verification.

### SilverBirch seed

From a PowerShell session, set the password interactively and pass it to the seed process; do not place its value in source, command history, or chat:

```powershell
$s = Read-Host 'Seed password' -AsSecureString
$env:SEED_DEFAULT_PASSWORD = [System.Net.NetworkCredential]::new('', $s).Password
if (-not $env:SEED_DEFAULT_PASSWORD) { throw 'Set SEED_DEFAULT_PASSWORD first.' }
python scripts/seed_silverbirch.py
Remove-Item Env:SEED_DEFAULT_PASSWORD
```

This only describes the expected local invocation. Confirm the database and roles before seeding; existing accounts are not given a new password by the seed.

### API Documentation

Once the server is running, access:
- Swagger UI: `http://localhost:8000/api/v1/docs`
- ReDoc: `http://localhost:8000/api/v1/redoc`

## Project Structure

```
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── api.py
│   │       └── endpoints/
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── logging.py
│   │   └── middleware.py
│   ├── db/
│   │   ├── base.py
│   │   └── session.py
│   ├── models/
│   ├── schemas/
│   └── services/
├── tests/
├── Dockerfile
└── pyproject.toml
```

## Environment Variables

See the repository `.env.example` for variable names only. Keep actual secrets out of source control. Configure database tests explicitly to use `test_estate_db`; never use `estate_db` for tests.

## License

MIT License