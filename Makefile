# Estate Manager - Makefile
.PHONY: all help up down logs backend worker beat build build-backend build-workers verify redis reset install rebuild provision-silverbirch apply-password-policy

all: verify

help:
	@echo "Make targets: up down logs backend worker beat build build-backend build-workers verify redis reset install rebuild provision-silverbirch"
	@echo "Default: make verify"

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

backend:
	docker compose up -d backend

worker:
	docker compose up -d worker

beat:
	docker compose up -d beat

build:
	docker compose build --no-cache

build-backend:
	docker compose build --no-cache backend

build-workers:
	docker compose build --no-cache worker beat

verify:
	@echo "=== Service Status ==="
	docker compose ps --format "table {{.Name}}	{{.Status}}"
	@echo ""
	@echo "=== Backend Health ==="
	docker compose exec backend python3 -c "import http.client;c=http.client.HTTPConnection('localhost',8000);c.request('GET','/health');r=c.getresponse();print(f'/status:{r.status} {r.read().decode()}')"
	@echo ""
	@echo "=== Redis ==="
	docker exec estate-redis redis-cli ping
	@echo ""
	@echo "=== Celery Worker ==="
	docker compose exec worker python3 -c "from app.core.celery_app import celery_app;r=celery_app.control.inspect().ping();print(r)"

redis:
	@echo "Redis PING:"
	docker exec estate-redis redis-cli ping

reset:
	@echo "Flushing Redis..."
	docker exec estate-redis redis-cli FLUSHALL
	@echo "Restarting services..."
	docker compose restart backend worker beat
	@echo "Reset complete."

install:
	pip install --upgrade pip
	pip install -r backend/requirements.lock.txt

rebuild: down build up verify
	@echo "Rebuild complete."

# Push SilverBirch staff + Excel plot accounts to the backend and refresh SilverBirch_accounts/
provision-silverbirch:
	cd backend && python3 scripts/provision_silverbirch_backend.py

# Apply migration 014 + flag accounts still on temporary default passwords
apply-password-policy:
	cd backend && python3 scripts/apply_must_change_password.py

