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
$env:SECRET_KEY="dev-secret-key-do-not-use-in-production-2024"
$env:JWT_SECRET_KEY="dev-jwt-secret-key-do-not-use-in-production-2024"
$env:DATABASE_URL="postgresql+asyncpg://estate_user:estate_password@localhost:5432/estate_db"
$env:REDIS_URL="redis://localhost:6379"
$env:ENVIRONMENT="development"
$env:DEBUG="true"

# Start the development server
uvicorn app.main:app --reload
```

## Local Development (Windows PowerShell)

If you prefer an isolated virtual environment when working locally, create and activate one before installing packages:

```powershell
# Create and activate virtualenv
$env:VENV_PATH=".venv"
python -m venv $env:VENV_PATH
& $env:VENV_PATH\Scripts\Activate.ps1

# Install pinned dependencies used by CI/Docker
pip install -r requirements.lock.txt -r requirements-dev.txt

# Copy example env and run
copy .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --env-file .env
```

## Docker (recommended for parity with CI)

Rebuild images and recreate containers when you change code or dependencies:

```powershell
docker compose build
docker compose up -d --force-recreate
docker compose ps
```

> Note: `pyproject.toml` and `poetry.lock` are present for tooling compatibility.
> The canonical install path used by CI and Docker is `pip install -r requirements.lock.txt -r requirements-dev.txt`.

### Testing

```bash
# Run the full test suite against the Postgres-backed test DB
$env:DATABASE_URL="postgresql+asyncpg://test_user:test_password@localhost:5432/test_estate_db"
pip install -r requirements.lock.txt -r requirements-dev.txt
python -m pytest tests/ -q

# Run tests with coverage
pytest --cov=app --cov-report=html
```

### Local PostgreSQL Test Database

The backend tests expect a Postgres database named `test_estate_db`. The verification path used the local service and confirmed the async session fix under the real Postgres DB URL.

If you prefer a lightweight fallback for quick iteration, set:

```bash
$env:PYTEST_ALLOW_SQLITE="1"
```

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