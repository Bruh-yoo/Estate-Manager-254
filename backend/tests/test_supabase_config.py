"""Unit tests for Supabase PostgreSQL URL normalization, pooling, and Alembic config."""

from __future__ import annotations

from app.core.config import Settings
from app.db.url import (
    ensure_async_scheme,
    is_supabase_url,
    is_transaction_pooler_url,
    normalize_async_database_url,
    normalize_sync_database_url,
)


def test_supabase_transaction_pooler_url_normalization() -> None:
    raw = (
        "postgresql://postgres.projref:p%40ss%231@aws-0-eu-west-1.pooler.supabase.com:6543"
        "/postgres?sslmode=require&pgbouncer=true"
    )
    assert is_supabase_url(raw)
    assert is_transaction_pooler_url(raw)

    async_url, connect_args = normalize_async_database_url(raw, environment="production")
    assert async_url.startswith("postgresql+asyncpg://postgres.projref:p%40ss%231@")
    assert "sslmode=" not in async_url
    assert "pgbouncer=" not in async_url
    assert connect_args["ssl"] == "require"
    assert connect_args["statement_cache_size"] == 0
    assert connect_args["prepared_statement_cache_size"] == 0

    sync_url = normalize_sync_database_url(raw, environment="production")
    assert sync_url.startswith("postgresql://postgres.projref:p%40ss%231@")
    assert "pgbouncer=" not in sync_url
    assert "sslmode=require" in sync_url


def test_sync_url_converts_asyncpg_ssl_param_to_sslmode() -> None:
    raw = "postgresql+asyncpg://postgres:pw@db.example.supabase.co:5432/postgres?ssl=require"
    sync_url = normalize_sync_database_url(raw, environment="production")
    assert sync_url.startswith("postgresql://")
    assert "ssl=require" not in sync_url
    assert "sslmode=require" in sync_url


def test_session_pooler_preserves_prepared_statements() -> None:
    raw = "postgres://postgres.projref:pw@aws-0-us-east-1.pooler.supabase.com:5432/postgres"
    assert ensure_async_scheme(raw).startswith("postgresql+asyncpg://")
    assert not is_transaction_pooler_url(raw)

    async_url, connect_args = normalize_async_database_url(raw, environment="development")
    assert async_url.startswith("postgresql+asyncpg://")
    assert connect_args["ssl"] == "require"
    assert "statement_cache_size" not in connect_args


def test_settings_accepts_supabase_database_url_without_postgres_password() -> None:
    s = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        DATABASE_URL="postgresql://postgres.abc:secret@aws-0-eu-west-1.pooler.supabase.com:6543/postgres?sslmode=require",
        DIRECT_URL="postgresql://postgres.abc:secret@aws-0-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require",
        SECRET_KEY="s" * 32,
        JWT_SECRET_KEY="j" * 32,
        JWT_PRIVATE_KEY="dummy-private-key",
        JWT_PUBLIC_KEY="dummy-public-key",
    )
    assert str(s.DATABASE_URL).startswith("postgresql+asyncpg://")
    assert "ssl=require" not in str(s.DATABASE_URL)
    assert str(s.DIRECT_URL).endswith("sslmode=require")


def test_build_engine_for_supabase_pooler_sets_pool_and_connect_args(monkeypatch) -> None:
    import app.db.session as session_mod

    captured: dict = {}

    def fake_create_async_engine(url: str, **kwargs):
        captured["url"] = url
        captured["kwargs"] = kwargs
        return object()

    monkeypatch.setattr(session_mod, "create_async_engine", fake_create_async_engine)
    monkeypatch.setattr(session_mod, "engine", None)
    monkeypatch.setattr(
        session_mod.settings,
        "DATABASE_URL",
        "postgresql://postgres.proj:pw@aws-0-eu-west-1.pooler.supabase.com:6543/postgres?sslmode=require&pgbouncer=true",
    )
    monkeypatch.setattr(session_mod.settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(session_mod.settings, "DB_POOL_SIZE", None)
    monkeypatch.setattr(session_mod.settings, "DB_MAX_OVERFLOW", None)
    monkeypatch.setattr(session_mod.settings, "DB_USE_NULL_POOL", False)

    session_mod._build_engine()
    assert captured["url"].startswith("postgresql+asyncpg://")
    assert "sslmode=" not in captured["url"]
    assert "pgbouncer=" not in captured["url"]
    assert captured["kwargs"]["pool_size"] == 5
    assert captured["kwargs"]["max_overflow"] == 10
    assert captured["kwargs"]["connect_args"]["statement_cache_size"] == 0
    assert captured["kwargs"]["connect_args"]["prepared_statement_cache_size"] == 0
    assert captured["kwargs"]["connect_args"]["ssl"] == "require"
