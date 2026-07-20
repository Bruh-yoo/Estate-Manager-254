"""
Token blacklist service for logout functionality.

When a user logs out, their access token is added to a Redis blacklist
so that subsequent requests with that token are rejected.
"""

from typing import Optional
import structlog
from redis import Redis
from app.core.config import settings

logger = structlog.get_logger()


class TokenBlacklistService:
    """
    Manages JWT token blacklist using Redis.
    
    When a user logs out, their token is added to the blacklist with
    an expiration time matching the token's original expiration.
    """
    
    def __init__(self):
        """Initialize Redis connection."""
        try:
            self.redis = Redis.from_url(str(settings.REDIS_URL), decode_responses=True)
            self.redis.ping()
        except Exception as e:
            logger.warning("Redis connection failed, token blacklist disabled", error=str(e))
            self.redis = None
    
    async def blacklist_token(self, token: str, expires_in_seconds: int) -> bool:
        """
        Add a token to the blacklist.
        
        Args:
            token: The JWT token to blacklist
            expires_in_seconds: Seconds until token expiration
            
        Returns:
            True if successful, False if Redis unavailable
        """
        if not self.redis:
            return False
        
        try:
            # Store with key "blacklist:{token}" and expiry
            key = f"blacklist:{token}"
            self.redis.setex(key, expires_in_seconds, "1")
            logger.info("token_blacklisted", token_id=token[:10])
            return True
        except Exception as e:
            logger.error("blacklist_error", error=str(e))
            return False
    
    async def is_blacklisted(self, token: str) -> bool:
        """
        Check if a token is blacklisted.
        
        Args:
            token: The JWT token to check
            
        Returns:
            True if blacklisted, False otherwise
        """
        if not self.redis:
            return False
        
        try:
            key = f"blacklist:{token}"
            return self.redis.exists(key) > 0
        except Exception as e:
            logger.error("blacklist_check_error", error=str(e))
            return False


# Global instance
blacklist_service = TokenBlacklistService()