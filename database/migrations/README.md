# Database migration locations

This directory contains `excel_import.py` and its `ExcelImporter` class, not the
application's Alembic migration history. The schema migration source of truth is
[`backend/alembic/`](../../backend/alembic/), with version files under
[`backend/alembic/versions/`](../../backend/alembic/versions/).

Do not apply, downgrade, or generate migrations without explicit authorization,
a verified backup, and an approved restore plan. Never use a database reset or
volume-removal command to test a migration.

Related references:

- [Backend database and test-safety notes](../../backend/README.md)
- [Testing standards](../../docs/standards/TESTING_STANDARDS.md)
- [Async SQLAlchemy/Alembic ADR](../../docs/architecture/adr/0003-async-sqlalchemy-alembic.md)

## Current remediation migration graph

The reviewed work currently defines a single final Alembic head:

- `020_merge_019_security_heads` reconciles the two existing 019 heads.
- `021_role_based_rls` replaces GUC-bypass authorization with PostgreSQL role checks.
- `022_audit_chain_v2` adds per-estate/global audit chain metadata.

The existing `019_audit_log_missing_columns` and `019_supabase_lockdown` revision
identifiers must be preserved. No database migration is authorized until the
role, RLS, audit-chain, and downgrade behavior is tested against a separately
verified disposable PostgreSQL database.
