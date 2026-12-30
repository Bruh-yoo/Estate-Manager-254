---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/standards/TESTING_STANDARDS.md"
  - "docs/architecture/adr/0003-async-sqlalchemy-alembic.md"
---

# Database Migrations

## Overview

This directory documents the database migration strategy for Estate Manager. The actual Alembic migrations are located in `backend/alembic/` and are the source of truth for database schema changes.

## Migration Strategy

### Current push-preparation notes

- Application DB: `estate_db`; do not use it for tests or migration trials.
- Test/migration trial DB: dedicated Compose `postgres-test` service, database `test_estate_db`.
- The local DB reports Alembic revision `019_audit_log_missing_columns`; migration file 019 is untracked in Git and must be reviewed/tracked before release.
- No migration was applied during this preparation. Fresh-database migration and rollback remain unverified; run trials only against an isolated disposable PostgreSQL test database.

### Current release-preparation notes

- Use the `estate-rebuild` Compose project and confirm the intended database before migration work.
- Tests and disposable migration trials must use the dedicated `postgres-test` service/database (`test_estate_db`), never `estate_db`.
- The local database reports Alembic revision `019_audit_log_missing_columns`; migration 019 is currently untracked in Git and must be reviewed/tracked before a push.
- Focused Postgres tests passed against `test_estate_db`; full schema parity remains unverified. Never test against `estate_db`.

### Source of Truth

All database migrations are managed by **Alembic** in the `backend/alembic/` directory. This ensures:
- Version-controlled schema changes
- Automated migration generation
- Consistent deployment across environments

### Directory Structure

```
backend/alembic/
├── env.py              # Alembic environment configuration
├── script.py.mako        # Migration template
├── versions/             # Migration scripts
│   ├── 001_initial.py
│   ├── 002_add_members.py
│   └── ...
└── alembic.ini           # Alembic configuration
```

## Creating Migrations

### Auto-generate from Models

```bash
# Generate migration from model changes
cd backend
alembic revision --autogenerate -m "description of changes"

# Apply migration
alembic upgrade head
```

### Manual Migration

```bash
# Create empty migration
alembic revision -m "description of changes"

# Edit the generated file
# alembic/versions/<hash>_description.py
```

## Migration Best Practices

### Naming Conventions

- Use descriptive names: `add_payment_reference_to_contributions`
- Use snake_case for migration files
- Include ticket/issue number if applicable

### Testing Migrations

```bash
# Test migration in development
alembic upgrade head

# Test rollback
alembic downgrade -1

# Test full cycle
alembic downgrade base
alembic upgrade head
```

### Production Deployment

1. Backup database before migration
2. Run migration during maintenance window
3. Verify data integrity after migration
4. Have rollback plan ready

## Related Documents

- [Testing Standards](docs/standards/TESTING_STANDARDS.md)
- [Async SQLAlchemy ADR](docs/architecture/adr/0003-async-sqlalchemy-alembic.md)
- [Database Architecture](../erd/DATABASE_ERD.md)