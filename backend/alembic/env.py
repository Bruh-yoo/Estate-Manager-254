"""Alembic environment configuration."""

from logging.config import fileConfig

from sqlalchemy import create_engine, pool

from alembic import context
from app.core.config import settings
from app.db.session import Base
import app.models
from app.models import communications, gate
from app.db.url import normalize_sync_database_url

# this is the Alembic Config object
config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata for 'autogenerate' support
target_metadata = Base.metadata

_raw_migration_url = str(settings.DIRECT_URL or settings.DATABASE_URL)
_sync_migration_url = normalize_sync_database_url(
    _raw_migration_url, environment=settings.ENVIRONMENT
)
# Escape '%' for ConfigParser interpolation while keeping raw URL for create_engine.
config.set_main_option("sqlalchemy.url", _sync_migration_url.replace("%", "%%"))


def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    context.configure(
        url=_sync_migration_url,
        target_metadata=target_metadata,
        literal_bind=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode."""
    connectable = create_engine(
        _sync_migration_url,
        poolclass=pool.NullPool,
        pool_pre_ping=True,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
