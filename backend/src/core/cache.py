"""
Redis cache configuration and connection management
"""
from typing import Any, Optional, Union
import json
import structlog
import aioredis
from aioredis import Redis

from src.core.config import get_settings
from src.core.exceptions import CacheError

logger = structlog.get_logger(__name__)

# Global Redis connection
redis_client: Optional[Redis] = None


async def init_cache():
    """Initialize Redis cache connection."""
    global redis_client
    
    settings = get_settings()
    
    try:
        # Create Redis connection
        redis_client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=settings.redis_pool_size,
        )
        
        # Test connection
        await redis_client.ping()
        
        logger.info("Cache initialized successfully")
        
    except Exception as e:
        logger.error("Failed to initialize cache", error=str(e))
        raise CacheError(f"Cache initialization failed: {str(e)}")


async def get_cache() -> Redis:
    """Get Redis cache client."""
    if redis_client is None:
        raise CacheError("Cache not initialized")
    return redis_client


async def close_cache():
    """Close Redis connections."""
    global redis_client
    if redis_client:
        await redis_client.close()
        logger.info("Cache connections closed")


class CacheManager:
    """Cache manager for common cache operations."""
    
    def __init__(self):
        self.settings = get_settings()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        try:
            cache = await get_cache()
            value = await cache.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error("Cache get error", key=key, error=str(e))
            return None
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """Set value in cache."""
        try:
            cache = await get_cache()
            ttl = ttl or self.settings.cache_ttl_default
            serialized_value = json.dumps(value, default=str)
            await cache.setex(key, ttl, serialized_value)
            return True
        except Exception as e:
            logger.error("Cache set error", key=key, error=str(e))
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        try:
            cache = await get_cache()
            result = await cache.delete(key)
            return bool(result)
        except Exception as e:
            logger.error("Cache delete error", key=key, error=str(e))
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        try:
            cache = await get_cache()
            result = await cache.exists(key)
            return bool(result)
        except Exception as e:
            logger.error("Cache exists error", key=key, error=str(e))
            return False
    
    async def incr(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment counter in cache."""
        try:
            cache = await get_cache()
            result = await cache.incrby(key, amount)
            return result
        except Exception as e:
            logger.error("Cache increment error", key=key, error=str(e))
            return None
    
    async def expire(self, key: str, ttl: int) -> bool:
        """Set TTL for existing key."""
        try:
            cache = await get_cache()
            result = await cache.expire(key, ttl)
            return bool(result)
        except Exception as e:
            logger.error("Cache expire error", key=key, error=str(e))
            return False
    
    def generate_cache_key(self, prefix: str, *args: Union[str, int]) -> str:
        """Generate standardized cache key."""
        key_parts = [prefix] + [str(arg) for arg in args]
        return ":".join(key_parts)


# Global cache manager instance
cache_manager = CacheManager()
