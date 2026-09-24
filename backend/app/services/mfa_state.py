"""Server-side MFA verification state.

When a privileged user successfully completes MFA, the token JTI is recorded
in a server-side store (Redis in production, in-memory fallback for tests).
get_current_user consults this store — a forged JWT carrying ``mfa_auth=true``
is **not** sufficient because the JTI must also exist here.
"""

import time
import structlog
from typing import Optional

from redis.asyncio import Redis
from app.core.config import settings

logger = structlog.get_logger()

# In-process fallback used when Redis is unavailable (e.g. SQLite test runs).
_IN_MEMORY: dict[str, tuple[str, float]] = {}


class MFAStateService:
    """Track MFA verification state keyed by token JTI."""

    def __init__(self):
        try:
            self.redis: Optional[Redis] = Redis.from_url(
                str(settings.REDIS_URL), decode_responses=True
            )
        except Exception:
            logger.warning("redis_init_failed", message="MFA state using in-memory fallback")
            self.redis = None

    async def set_mfa_state(self, jti: str, user_id: str, ttl: int = 1800) -> bool:
        """Record that the bearer of *jti* has completed MFA."""
        if not jti:
            return False
        try:
            key = f"mfa_state:{jti}"
            if self.redis:
                await self.redis.setex(key, ttl, user_id)
            else:
                _IN_MEMORY[jti] = (user_id, time.time() + ttl)
            return True
        except Exception:
            _IN_MEMORY[jti] = (user_id, time.time() + ttl)
            return True

    async def is_mfa_authenticated(self, jti: str) -> bool:
        """Return True when *jti* has a valid (non-expired) MFA state.

        The read path MUST mirror the write path's fallback: ``set_mfa_state``
        stores state in ``_IN_MEMORY`` whenever the Redis write fails, so a
        Redis read failure has to consult ``_IN_MEMORY`` too. Previously a
        failed write (memory) followed by a failed read returned False,
        locking out users who had genuinely completed MFA. In-memory entries
        are only ever created here — after a real server-side MFA
        verification — and always carry an expiry, so falling back does not
        weaken the check against forged JWTs.
        """
        if not jti:
            return False

        def _from_memory() -> bool:
            entry = _IN_MEMORY.get(jti)
            return bool(entry and entry[1] > time.time())

        try:
            if self.redis:
                if await self.redis.exists(f"mfa_state:{jti}") > 0:
                    return True
                # Redis reachable but key absent: a previous write may have
                # fallen back to memory, so check there as well.
                return _from_memory()
            return _from_memory()
        except Exception:
            # Redis unreachable: mirror set_mfa_state's in-memory fallback.
            return _from_memory()

    async def clear_mfa_state(self, jti: str) -> bool:
        """Remove MFA state for *jti* (e.g. on logout)."""
        if not jti:
            return False
        # Always clear both stores: whichever one accepted the write must be
        # cleared, mirroring the write path's fallback behaviour.
        _IN_MEMORY.pop(jti, None)
        if self.redis:
            try:
                await self.redis.delete(f"mfa_state:{jti}")
            except Exception:
                # Redis unreachable; the in-memory copy (if any) is already
                # removed and the Redis key expires via its TTL.
                pass
        return True

    def clear_all(self) -> None:
        """Wipe in-memory store — used by test fixtures between runs."""
        _IN_MEMORY.clear()


mfa_state_service = MFAStateService()