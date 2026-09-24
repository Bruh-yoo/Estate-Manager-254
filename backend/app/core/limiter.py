"""
Shared application-wide rate limiter.

Uses a single Limiter instance for the whole application so that
``app.state.limiter``, the endpoint decorators, and the RateLimitExceeded
handler all reference the same object.

Storage: Redis (``settings.REDIS_URL``) so counters are shared across
workers. If Redis is unreachable at import time the limiter degrades to
in-process memory storage and logs a warning — a rate-limiter outage must
not take down authentication endpoints.
"""

import structlog
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

logger = structlog.get_logger()

_REDIS_URI = str(settings.REDIS_URL)


def _resolve_storage_uri() -> str:
    """Return the Redis storage URI when reachable, else in-memory fallback."""
    try:
        import redis as _redis

        client = _redis.Redis.from_url(_REDIS_URI, socket_connect_timeout=1)
        client.ping()
        return _REDIS_URI
    except Exception as exc:  # pragma: no cover - depends on environment
        logger.warning(
            "rate_limiter_redis_unavailable",
            error=str(exc),
            fallback="memory://",
        )
        return "memory://"


# ---------------------------------------------------------------------------
# Shared limiter instance
# ---------------------------------------------------------------------------

limiter: Limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=_resolve_storage_uri(),
    # Per-endpoint limits are declared on the decorators; no global default.
    default_limits=[],
)

__all__ = ["limiter"]