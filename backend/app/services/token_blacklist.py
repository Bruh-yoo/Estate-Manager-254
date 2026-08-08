"""
Token blacklist service for logout functionality.

When a user logs out, their access token is added to a Redis blacklist
so that subsequent requests with that token are rejected.
"""

import structlog
from redis.asyncio import Redis
from app.core.config import settings

logger = structlog.get_logger()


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

    async def blacklist_token(self, token: str, expires_in_seconds: int) -> bool:
        """
        Add a token (or its JTI) to the blacklist.
        """
        if not self.redis:
            return False

        try:
            key = f"blacklist:{token}"
            await self.redis.setex(key, expires_in_seconds, "1")
            logger.info("token_blacklisted", token_prefix=token[:10])
            return True
        except Exception as e:
            logger.error("blacklist_error", error=str(e))
            return False

    async def blacklist_jti(self, jti: str, expires_in_seconds: int) -> bool:
        """
        Add a JTI to the blacklist for RTR.
        """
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
        Check if a token or its JTI is blacklisted.
        """
        if not self.redis:
            return False

        try:
            # Check if token itself is blacklisted (for logout)
            key = f"blacklist:{token}"
            if await self.redis.exists(key):
                return True

            # Note: JTI check should happen in the decoding process if JTI is available
            return False
        except Exception as e:
            logger.error("blacklist_check_error", error=str(e))
            return False

    async def is_jti_blacklisted(self, jti: str) -> bool:
        """Check if JTI is blacklisted."""
        if not self.redis:
            return False
        try:
            return await self.redis.exists(f"jti_blacklist:{jti}") > 0
        except Exception as e:
            return False

    async def revoke_user_sessions(self, user_id: str) -> bool:
        """Revoke all sessions for a user (e.g., after security breach)."""
        if not self.redis:
            return False
        try:
            key = f"user_revoked:{user_id}"
            # Revoke for 24 hours
            await self.redis.setex(key, 86400, "1")
            return True
        except Exception as e:
            return False

    async def is_user_revoked(self, user_id: str) -> bool:
        """Check if user sessions are revoked."""
        if not self.redis:
            return False
        try:
            return await self.redis.exists(f"user_revoked:{user_id}") > 0
        except Exception as e:
            return False


# Global instance
blacklist_service = TokenBlacklistService()
