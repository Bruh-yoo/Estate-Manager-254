"""Database URL normalization helpers for PostgreSQL, asyncpg, Alembic, and Supabase."""

from __future__ import annotations

import ssl as ssl_module
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_SUPABASE_HOST_SUFFIXES = (".supabase.co", ".pooler.supabase.com", ".supabase.in")
_ASYNC_STRIP_QUERY_KEYS = frozenset(
    {
        "sslmode",
        "ssl",
        "pgbouncer",
        "channel_binding",
        "connect_timeout",
        "sslrootcert",
        "sslcert",
        "sslkey",
        "prepared_statement_cache_size",
        "statement_cache_size",
    }
)
_SYNC_STRIP_QUERY_KEYS = frozenset(
    {
        "ssl",
        "pgbouncer",
        "prepared_statement_cache_size",
        "statement_cache_size",
    }
)
_VALID_ASYNCPG_SSL_MODES = frozenset(
    {"disable", "allow", "prefer", "require", "verify-ca", "verify-full"}
)


def is_supabase_url(url: str) -> bool:
    """Return True if the connection URL targets a Supabase-hosted database."""
    if not url or url.startswith("sqlite"):
        return False
    host = (urlsplit(url).hostname or "").lower()
    return host.endswith(_SUPABASE_HOST_SUFFIXES)


def is_transaction_pooler_url(url: str) -> bool:
    """Return True if the URL targets Supabase/PgBouncer transaction pooling (port 6543 or pgbouncer=true)."""
    if not url or url.startswith("sqlite"):
        return False
    parts = urlsplit(url)
    if parts.port == 6543:
        return True
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    return query.get("pgbouncer", "").strip().lower() in ("1", "true", "yes")


def ensure_async_scheme(url: str) -> str:
    """Normalize Postgres URI schemes (postgres://, postgresql://, +psycopg2) to postgresql+asyncpg://."""
    if not url or url.startswith("sqlite"):
        return url
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme in ("postgres", "postgresql", "postgresql+psycopg2"):
        return urlunsplit(("postgresql+asyncpg", *parts[1:]))
    return url


def _resolve_ssl_connect_arg(
    ssl_mode: str | None,
    sslrootcert: str | None,
    *,
    require_tls: bool,
) -> Any | None:
    """Translate libpq/URI SSL parameters into a value accepted by asyncpg.connect(ssl=...)."""
    if sslrootcert:
        ctx = ssl_module.create_default_context(cafile=sslrootcert)
        ctx.check_hostname = ssl_mode == "verify-full"
        ctx.verify_mode = ssl_module.CERT_REQUIRED
        return ctx

    if ssl_mode:
        normalized = ssl_mode.strip().lower()
        if normalized in ("disable", "false", "0"):
            return "require" if require_tls else False
        if normalized in ("true", "1"):
            return True
        if normalized in _VALID_ASYNCPG_SSL_MODES:
            return normalized

    if require_tls:
        return "require"
    return None


def normalize_async_database_url(
    url: str,
    environment: str = "development",
    *,
    disable_prepared_statements: bool | None = None,
) -> tuple[str, dict[str, Any]]:
    """Build an asyncpg-safe SQLAlchemy URL and connect_args from a Postgres/Supabase URL."""
    if not url or url.startswith("sqlite"):
        return url, {}

    normalized_url = ensure_async_scheme(url)
    parts = urlsplit(normalized_url)
    query_pairs = parse_qsl(parts.query, keep_blank_values=True)
    query_map = {k.lower(): v for k, v in query_pairs}

    ssl_mode = query_map.get("sslmode") or query_map.get("ssl")
    sslrootcert = query_map.get("sslrootcert")
    require_tls = environment in ("staging", "production") or is_supabase_url(normalized_url)

    connect_args: dict[str, Any] = {}
    ssl_arg = _resolve_ssl_connect_arg(ssl_mode, sslrootcert, require_tls=require_tls)
    if ssl_arg is not None:
        connect_args["ssl"] = ssl_arg

    use_no_prepared_statements = (
        disable_prepared_statements
        if disable_prepared_statements is not None
        else is_transaction_pooler_url(normalized_url)
    )
    if use_no_prepared_statements:
        connect_args["statement_cache_size"] = 0
        connect_args["prepared_statement_cache_size"] = 0

    kept_pairs = [(k, v) for k, v in query_pairs if k.lower() not in _ASYNC_STRIP_QUERY_KEYS]
    clean_query = urlencode(kept_pairs)
    clean_url = urlunsplit((parts.scheme, parts.netloc, parts.path, clean_query, parts.fragment))
    return clean_url, connect_args


def normalize_sync_database_url(url: str, environment: str = "development") -> str:
    """Build a psycopg2-safe synchronous SQLAlchemy URL for Alembic migrations."""
    if not url:
        return url
    if url.startswith("sqlite"):
        return url.replace("+aiosqlite", "")

    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme in ("postgres", "postgresql+asyncpg", "postgresql+psycopg2"):
        scheme = "postgresql"

    query_pairs = parse_qsl(parts.query, keep_blank_values=True)
    query_map = {k.lower(): v for k, v in query_pairs}

    kept_pairs = [(k, v) for k, v in query_pairs if k.lower() not in _SYNC_STRIP_QUERY_KEYS]

    ssl_value = query_map.get("ssl")
    has_sslmode = "sslmode" in query_map
    if not has_sslmode and ssl_value:
        mapped_mode = "require" if ssl_value.strip().lower() in ("true", "1") else ssl_value
        kept_pairs.append(("sslmode", mapped_mode))
        has_sslmode = True

    if not has_sslmode and (environment in ("staging", "production") or is_supabase_url(url)):
        kept_pairs.append(("sslmode", "require"))

    clean_query = urlencode(kept_pairs)
    return urlunsplit((scheme, parts.netloc, parts.path, clean_query, parts.fragment))
