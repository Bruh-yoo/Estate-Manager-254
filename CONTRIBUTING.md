# Contributing to Estate Manager

## Development Setup

### Prerequisites
- Node.js 20+
- Python 3.11+
- Docker & Docker Compose
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/Bruh-yoo/Estate-Manager-254.git
cd Estate-Manager-254

# Create environment file
cp .env.example .env   # edit .env and fill in secrets

# Option A — Docker (recommended)
docker-compose up -d
docker-compose exec backend alembic upgrade head

# Option B — Local
# Backend (requires Python 3.11+, PostgreSQL 15+, Redis 7+)
cd backend
poetry install
# Set required env vars (PowerShell)
$env:SECRET_KEY="dev-secret-key-do-not-use-in-production-2024"
$env:JWT_SECRET_KEY="dev-jwt-secret-key-do-not-use-in-production-2024"
$env:DATABASE_URL="postgresql+asyncpg://estate_user:estate_password@localhost:5432/estate_db"
$env:REDIS_URL="redis://localhost:6379"
$env:ENVIRONMENT="development"
$env:DEBUG="true"
uvicorn app.main:app --reload

# Frontend (requires Node.js 20+)
cd ../frontend
npm install
npm run dev   # http://localhost:4028
```

## Project Structure

- `frontend/` - Next.js frontend application
- `backend/` - FastAPI backend application
- `mobile/` - React Native mobile application
- `database/` - Database schema and migrations
- `ai/` - AI services and agents
- `docs/` - Documentation

## Development Guidelines

### Code Style
- Python: Black + isort + flake8 (line length 100)
- TypeScript: ESLint + Prettier (2-space indent)
- Commit messages: Conventional commits

### Branch Naming

```
feature/<ticket>-short-description   # new features
fix/<ticket>-short-description        # bug fixes
hotfix/<ticket>-short-description     # production hotfixes
chore/<ticket>-short-description      # tooling / deps
docs/<ticket>-short-description       # documentation only
```

### Commit Message Format

```
<type>(<scope>): <short summary>

[optional body]

[optional footer: BREAKING CHANGE or closes #issue]
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

Examples:
```
feat(payments): add M-PESA STK push callback handler
fix(auth): resolve token refresh race condition
docs(api): document /finance endpoint group
```

### Testing

```bash
# Backend — requires test_estate_db PostgreSQL database
cd backend
$env:DATABASE_URL="postgresql+asyncpg://test_user:test_password@localhost:5432/test_estate_db"
python -m pytest tests/ -q
pytest --cov=app --cov-report=html

# Frontend
cd frontend
npm test
npm run type-check

# All tests via helper script (Linux/macOS)
bash verify-tests.sh
```

- Unit tests for all modules
- Integration tests for APIs
- E2E tests for user flows
- Minimum 95% backend coverage, 90% frontend coverage required

### Pull Requests
1. Create feature branch
2. Write tests
3. Update documentation
4. Submit PR
5. Code review
6. Merge

## AI Build Prompts

This project uses 51 AI build prompts. Each prompt is a self-contained instruction for an AI coding agent.

### Running AI Agents
Each markdown file (01-51) can be used as a prompt for an AI coding agent to build that specific module.

## License

By contributing, you agree to the MIT License.