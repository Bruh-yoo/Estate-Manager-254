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
