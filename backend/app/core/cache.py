"""
Cache service for Redis-backed caching.

This module provides async caching functionality using Redis.
Caching is used to:
- Store session data
- Cache frequently accessed data
- Store temporary values (e.g., password reset tokens)
- Implement rate limiting counters

The cache service is designed as a singleton to maintain
a single Redis connection pool throughout the application.
"""

import json
from typing import Any, Optional

import redis.asyncio as redis

from app.core.config import settings


class CacheService:
    """
    Async cache service backed by Redis.
    
    Provides get/set/delete operations with TTL support.
    This service is used for caching database queries,
    session storage, and other temporary data.
    
    The service is implemented as a singleton to ensure
    only one Redis connection is maintained.
    
    Usage:
        cache = await CacheService.get_instance()
        await cache.set_cached("user:123", {"name": "John"}, ttl=3600)
        data = await cache.get_cached("user:123")
    """
    
    # Class-level singleton instance
    _instance: Optional["CacheService"] = None
    
    # Redis client connection
    _redis: Optional[redis.Redis] = None

    def __init__(self):
        """
        Initialize cache service.
        
        Note: Use get_instance() instead of direct instantiation
        to get the singleton instance.
        """
        self._redis = None

    @classmethod
    async def get_instance(cls) -> "CacheService":
        """
        Get singleton instance of cache service.
        
        Creates the Redis connection on first call and returns
        the same instance on subsequent calls.
        
        Returns:
            CacheService: The singleton cache service instance
        """
        if cls._instance is None:
            cls._instance = cls()
            cls._instance._redis = redis.from_url(str(settings.REDIS_URL))
        return cls._instance

    async def get_cached(self, key: str) -> Optional[Any]:
        """
        Get a value from cache.
        
        Retrieves a value from Redis and deserializes it from JSON.
        Returns None if the key doesn't exist or Redis is unavailable.
        
        Args:
            key: Cache key to retrieve
            
        Returns:
            The cached value (deserialized from JSON) or None
        """
        if not self._redis:
            return None
        
        cached = await self._redis.get(key)
        if cached:
            return json.loads(cached)
        return None

    async def set_cached(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """
        Set a value in cache.
        
        Serializes the value to JSON and stores it in Redis
        with the specified time-to-live (TTL).
        
        Args:
            key: Cache key to set
            value: Value to cache (will be JSON serialized)
            ttl: Time to live in seconds (default 1 hour)
            
        Returns:
            True if successful, False if Redis is unavailable
        """
        if not self._redis:
            return False
        
        await self._redis.setex(key, ttl, json.dumps(value, default=str))
        return True

    async def delete(self, key: str) -> bool:
        """
        Delete a value from cache.
        
        Removes the specified key from Redis.
        
        Args:
            key: Cache key to delete
            
        Returns:
            True if key was deleted, False if it didn't exist or Redis unavailable
        """
        if not self._redis:
            return False
        
        result = await self._redis.delete(key)
        return result > 0

    async def clear_pattern(self, pattern: str) -> int:
        """
        Clear all keys matching a pattern.
        
        Useful for invalidating all cache entries for a resource
        (e.g., "user:*" to clear all user cache entries).
        
        Args:
            pattern: Redis key pattern (supports wildcards)
            
        Returns:
            Number of keys deleted
        """
        if not self._redis:
            return 0
        
        keys = await self._redis.keys(pattern)
        if keys:
            return await self._redis.unlink(*keys)
        return 0

    async def close(self) -> None:
        """
        Close Redis connection.
        
        Should be called on application shutdown to clean up
        the Redis connection pool.
        """
        if self._redis:
            await self._redis.close()
            self._redis = None


# =========================================================================
# FastAPI Dependency
# =========================================================================

async def get_cache() -> CacheService:
    """
    Get cache service instance for dependency injection.
    
    This function is used as a FastAPI dependency to inject
    the cache service into route handlers.
    
    Usage:
        @app.get("/cached")
        async def cached_endpoint(cache: CacheService = Depends(get_cache)):
            data = await cache.get_cached("key")
            return {"data": data}
    
    Returns:
        CacheService: The singleton cache service instance
    """
    return await CacheService.get_instance()