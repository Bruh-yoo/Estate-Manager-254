# Estate Manager Backend

FastAPI backend for the Estate Manager platform.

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
# Install dependencies
poetry install

# Create .env file
cp .env.example .env

# Run database migrations
alembic upgrade head

# Start the development server
uvicorn app.main:app --reload
```

### Testing

```bash
# Run tests with the default Postgres test database
pytest

# Run tests with coverage
pytest --cov=app --cov-report=html
```

### Local PostgreSQL Test Database

The backend tests expect a Postgres database named `test_estate_db`.
You can start the local test database with Docker Compose:

```bash
docker compose up -d postgres-test
```

Then set the test database URL before running tests:

```bash
# PowerShell
$env:DATABASE_URL = "postgresql+asyncpg://test_user:test_password@localhost:5433/test_estate_db"

# Bash
export DATABASE_URL="postgresql+asyncpg://test_user:test_password@localhost:5433/test_estate_db"
```

If you prefer a lightweight local fallback for fast iteration, set:

```bash
export PYTEST_ALLOW_SQLITE=1
```

### API Documentation

Once the server is running, access:
- Swagger UI: http://localhost:8000/api/v1/docs
- ReDoc: http://localhost:8000/api/v1/redoc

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