#!/bin/bash
# Setup script for Estate Manager development environment (Linux / macOS)
# Windows users: see the PowerShell equivalent commands in the comments below.

set -e

echo "Setting up Estate Manager development environment..."

# ── Environment file ──────────────────────────────────────────────────────────
if [ ! -f .env ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "  ⚠  Edit .env and fill in SECRET_KEY, JWT_SECRET_KEY, DATABASE_URL, etc."
fi

# ── Backend ───────────────────────────────────────────────────────────────────
echo "Installing backend dependencies (poetry)..."
cd backend
pip install --quiet poetry
poetry install
cd ..

# ── Frontend ──────────────────────────────────────────────────────────────────
echo "Installing frontend dependencies..."
cd frontend
npm install
cd ..

# ── Mobile ────────────────────────────────────────────────────────────────────
echo "Installing mobile dependencies..."
cd mobile
npm install
cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env with your database credentials and secret keys"
echo "  2. Start services:  docker-compose up -d"
echo "  3. Run migrations:  docker-compose exec backend alembic upgrade head"
echo "  4. Frontend dev:    cd frontend && npm run dev   → http://localhost:4028"
echo "  5. Backend dev:     cd backend && uvicorn app.main:app --reload  → http://localhost:8000"
echo ""
echo "Windows (PowerShell) equivalent:"
echo "  Copy-Item .env.example .env"
echo "  cd backend; pip install poetry; poetry install; cd .."
echo "  cd frontend; npm install; cd .."
echo "  cd mobile; npm install; cd .."
