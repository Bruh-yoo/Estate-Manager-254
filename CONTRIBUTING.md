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
git clone https://github.com/your-org/estate-manager.git
cd estate-manager

# Create environment file
cp .env.example .env

# Start development environment
docker-compose up -d

# Install backend dependencies
cd backend
pip install -r requirements.txt

# Install frontend dependencies
cd ../frontend
npm install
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
- Python: Black + isort + flake8
- TypeScript: ESLint + Prettier
- Commit messages: Conventional commits

### Testing
- Unit tests for all modules
- Integration tests for APIs
- E2E tests for user flows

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