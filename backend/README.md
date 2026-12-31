# Estate Manager Backend

FastAPI backend for the Estate Manager platform.

## Verified Status

The backend runtime path is now verified against the PostgreSQL-backed async session lifecycle used by the auth regression suite. Fresh evidence from the local verification run shows:

- `python -m pytest tests/test_auth.py -q` -> `5 passed, 48 warnings in 21.35s`
- The app imports cleanly when the expected environment variables are set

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

# Set the required environment variables for local runtime
# Supply runtime database settings from an untracked local environment file; test runs require TEST_DATABASE_URL.
$env:REDIS_URL="redis://localhost:6379"
$env:ENVIRONMENT="development"
$env:DEBUG="true"

# Start the development server
uvicorn app.main:app --reload
```

> Note: `pyproject.toml` and `poetry.lock` are present for tooling compatibility.
> The canonical install path used by CI and Docker is `pip install -r requirements.lock.txt -r requirements-dev.txt`.

### Testing

Backend tests require an explicit `TEST_DATABASE_URL` targeting the dedicated `test_estate_db` service with the restricted `estate_test_runner` role. The test harness never falls back to `DATABASE_URL`, SQLite, or an automatically created database. Before creating tables, it verifies the database identity, role privileges, access to other databases, and that the public schema is empty. Tests must not run against the estate database.

Set `TEST_DATABASE_URL` only after the dedicated test database role has been provisioned and independently verified. The CI workflow creates a restricted role in its ephemeral PostgreSQL service.

```powershell
python -m pytest tests/ -q
pytest --cov=app --cov-report=html --cov-fail-under=80
```

### Local PostgreSQL Test Database

For local runs, execute tests only from the backend container against the dedicated `postgres-test` service. Do not copy the estate database URL or credentials into `TEST_DATABASE_URL`.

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

See `.env.example` for required environment variables.

## License

MIT License