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

import ipaddress

import structlog
from fastapi import Request
from slowapi import Limiter

from app.core.config import settings

logger = structlog.get_logger()

_REDIS_URI = str(settings.REDIS_URL)


def _is_trusted_proxy(host: str) -> bool:
    """Return True if *host* falls within any configured TRUSTED_PROXY_CIDRS."""
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        return False
    for cidr in settings.TRUSTED_PROXY_CIDRS:
        try:
            if ip_obj in ipaddress.ip_network(cidr, strict=False):
                return True
        except ValueError:
            continue
    return False


def get_client_ip(request: Request) -> str:
    """Resolve client IP safely, trusting X-Forwarded-For only from configured proxies."""
    peer_host = request.client.host if request.client else "127.0.0.1"
    if _is_trusted_proxy(peer_host):
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Rightmost non-trusted hop or leftmost valid IP from trusted proxy chain
            for part in forwarded_for.split(","):
                candidate = part.strip()
                try:
                    ipaddress.ip_address(candidate)
                    return candidate
                except ValueError:
                    continue
        real_ip = request.headers.get("X-Real-IP", "").strip()
        if real_ip:
            try:
                ipaddress.ip_address(real_ip)
                return real_ip
            except ValueError:
                pass
    return peer_host


def _resolve_storage_uri() -> str:
    """Return Redis storage URI; fail loudly in staging/production if unreachable."""
    try:
        import redis as _redis

        client = _redis.Redis.from_url(_REDIS_URI, socket_connect_timeout=1)
        client.ping()
        return _REDIS_URI
    except Exception as exc:  # pragma: no cover - depends on environment
        if settings.ENVIRONMENT in ("staging", "production"):
            logger.error(
                "rate_limiter_redis_unavailable",
                environment=settings.ENVIRONMENT,
                error=str(exc),
            )
            raise RuntimeError(
                f"Redis is required for rate limiting in {settings.ENVIRONMENT}"
            ) from exc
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
    key_func=get_client_ip,
    storage_uri=_resolve_storage_uri(),
    # Per-endpoint limits are declared on the decorators; no global default.
    default_limits=[],
)

__all__ = ["get_client_ip", "limiter"]
