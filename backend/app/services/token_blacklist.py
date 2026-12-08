"""
Token blacklist service for logout functionality.

When a user logs out, their access token is added to a Redis blacklist
so that subsequent requests with that token are rejected.
"""

import hashlib
import time

import structlog
from redis.asyncio import Redis
from app.core.config import settings

logger = structlog.get_logger()

# In-process fallback used when Redis is unavailable (e.g. SQLite test runs).
# Server-side revocation state (token/JTI/user) must still work in that case.
_FALLBACK_BLACKLIST: set[str] = set()
_FALLBACK_JTI: set[str] = set()
# user_id -> (revoked_at_epoch_seconds, expires_at_epoch_seconds).
# Revocation stores a TIMESTAMP (not a bare flag): every token issued at or
# before the marker stays dead (including stolen refresh tokens), while a
# fresh login AFTER the marker gets a newer iat and remains valid. Entries
# expire after the same 24h TTL as the Redis key.
_FALLBACK_USER: dict[str, tuple[float, float]] = {}


class TokenBlacklistService:
    """
    Manages JWT token blacklist using async Redis.

    When a user logs out, their token is added to the blacklist with
    an expiration time matching the token's original expiration.
    """

    def __init__(self):
        """Initialise async Redis client (connection is lazy)."""
        try:
            self.redis: Redis | None = Redis.from_url(
                str(settings.REDIS_URL), decode_responses=True
            )
        except Exception as e:
            logger.warning("Redis init failed, token blacklist disabled", error=str(e))
            self.redis = None

    @staticmethod
    def _token_digest(token: str) -> str:
        """Hash tokens before storing in Redis so raw bearer JWTs are never persisted."""
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    async def blacklist_token(self, token: str, expires_in_seconds: int) -> bool:
        """
        Add a token's SHA-256 digest to the blacklist.
        """
        digest = self._token_digest(token)
        _FALLBACK_BLACKLIST.add(digest)
        if not self.redis:
            return False

        try:
            key = f"blacklist:{digest}"
            await self.redis.setex(key, expires_in_seconds, "1")
            logger.info("token_blacklisted", token_digest_prefix=digest[:12])
            return True
        except Exception as e:
            logger.error("blacklist_error", error=str(e))
            return False

    async def blacklist_jti(self, jti: str, expires_in_seconds: int) -> bool:
        """
        Add a JTI to the blacklist for RTR.
        """
        _FALLBACK_JTI.add(jti)
        if not self.redis:
            return False
        try:
            key = f"jti_blacklist:{jti}"
            await self.redis.setex(key, expires_in_seconds, "1")
            return True
        except Exception as e:
            logger.error("jti_blacklist_error", error=str(e))
            return False

    async def is_blacklisted(self, token: str) -> bool:
        """
        Check if a token is blacklisted (by SHA-256 digest, with legacy fallback).
        """
        digest = self._token_digest(token)
        if digest in _FALLBACK_BLACKLIST or token in _FALLBACK_BLACKLIST:
            return True
        if not self.redis:
            return False

        try:
            if await self.redis.exists(f"blacklist:{digest}"):
                return True
            if await self.redis.exists(f"blacklist:{token}"):
                return True
            return False
        except Exception as e:
            logger.error("blacklist_check_error", error=str(e))
            return False

    async def is_jti_blacklisted(self, jti: str) -> bool:
        """Check if JTI is blacklisted."""
        if jti in _FALLBACK_JTI:
            return True
        if not self.redis:
            return False
        try:
            return await self.redis.exists(f"jti_blacklist:{jti}") > 0
        except Exception as e:
            return False

    async def revoke_user_sessions(self, user_id: str) -> bool:
        """Revoke all sessions issued at or before *now* for a user.

        Stores a revocation timestamp (epoch seconds, 24h TTL) both in the
        in-process fallback and in Redis. Fail-closed for tokens without an
        ``iat`` claim while a revocation is active.
        """
        now = time.time()
        _FALLBACK_USER[user_id] = (now, now + 86400)
        if not self.redis:
            return False
        try:
            key = f"user_revoked:{user_id}"
            # Revoke for 24 hours; value = revocation epoch seconds.
            await self.redis.setex(key, 86400, str(now))
            return True
        except Exception as e:
            return False

    async def is_user_revoked(
        self, user_id: str, issued_at: float | int | None = None
    ) -> bool:
        """Check whether a token for *user_id* predates its session revocation.

        Args:
            user_id: Subject (token ``sub`` claim) to check.
            issued_at: The ``iat`` claim of the presented token. ``None`` means
                the token carries no usable issuance time; while a revocation
                marker exists that fails CLOSED (treated as revoked).

        Returns:
            True when the presented token must be rejected.

        Note:
            Infrastructure errors on the Redis read fail OPEN (revocation
            unknown) to stay consistent with the JTI/token blacklist checks
            in this module — revocations recorded in the in-process fallback
            are still enforced. Cross-worker revocation during a Redis outage
            is a documented residual limitation.
        """
        now = time.time()
        revoked_at: float | None = None

        entry = _FALLBACK_USER.get(user_id)
        if entry is not None:
            revoked_at_value, expires_at = entry
            if expires_at > now:
                revoked_at = revoked_at_value
            else:
                del _FALLBACK_USER[user_id]  # TTL elapsed -> no longer revoked

        if revoked_at is None and self.redis is not None:
            try:
                raw = await self.redis.get(f"user_revoked:{user_id}")
            except Exception:
                # Redis unavailable: fail open like is_jti_blacklisted() above.
                return False
            if raw is not None:
                try:
                    revoked_at = float(raw)
                except (TypeError, ValueError):
                    # Legacy non-numeric marker (e.g. "1"): fail closed until
                    # the key's TTL expires rather than honouring old tokens.
                    revoked_at = float("inf")

        if revoked_at is None:
            return False  # no active revocation for this user
        if issued_at is None:
            return True  # token cannot prove it was issued after the revocation
        try:
            return float(issued_at) < revoked_at
        except (TypeError, ValueError):
            return True


# Global instance
blacklist_service = TokenBlacklistService()
