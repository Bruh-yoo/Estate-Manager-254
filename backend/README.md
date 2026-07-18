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
# Run tests
pytest

# Run tests with coverage
pytest --cov=app --cov-report=html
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