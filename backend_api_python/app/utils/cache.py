"""
Cache utilities — in-memory only (Redis removed).

All Redis code has been removed; the CacheManager is now a thin wrapper
over a thread-safe in-memory dict with TTL expiry.  This is sufficient for
a single-process DuckDB deployment where the database itself handles
persistent queries and the cache is just a request-coalescing layer to
avoid hammering upstream APIs (yfinance, CoinGecko, etc.).
"""
import time
import threading
from typing import Optional, Any
import json

from app.utils.logger import get_logger

logger = get_logger(__name__)


class MemoryCache:
    """Thread-safe in-memory cache with TTL expiry."""

    def __init__(self):
        self._cache: dict[str, tuple[str, float]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[str]:
        with self._lock:
            if key in self._cache:
                data, expiry = self._cache[key]
                if expiry > time.time():
                    return data
                else:
                    del self._cache[key]
            return None

    def setex(self, key: str, ttl: int, value: str):
        with self._lock:
            expiry = time.time() + ttl
            self._cache[key] = (value, expiry)

    def delete(self, key: str):
        with self._lock:
            if key in self._cache:
                del self._cache[key]

    def clear(self):
        with self._lock:
            self._cache.clear()

    def keys(self) -> list[str]:
        """Return all non-expired keys (used by clear_cache for prefix scan)."""
        now = time.time()
        with self._lock:
            return [
                k for k, (_, expiry) in self._cache.items()
                if expiry > now
            ]


class CacheManager:
    """Cache manager — singleton, in-memory only."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True
        self._client = MemoryCache()

    def get(self, key: str) -> Optional[Any]:
        """Get cached value (JSON-deserialized)."""
        try:
            data = self._client.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"Cache read failed: {e}")
            return None

    def set(self, key: str, value: Any, ttl: int = 300):
        """Set cached value (JSON-serialized) with TTL in seconds."""
        try:
            self._client.setex(key, ttl, json.dumps(value))
        except Exception as e:
            logger.error(f"Cache write failed: {e}")

    def delete(self, key: str):
        """Delete a cached key."""
        try:
            self._client.delete(key)
        except Exception as e:
            logger.error(f"Cache delete failed: {e}")

    def delete_prefix(self, prefix: str):
        """Delete all keys starting with *prefix* (replaces Redis SCAN)."""
        try:
            for key in self._client.keys():
                if key.startswith(prefix):
                    self._client.delete(key)
        except Exception as e:
            logger.error(f"Cache prefix delete failed: {e}")

    def clear(self):
        """Clear all cached data."""
        try:
            self._client.clear()
        except Exception as e:
            logger.error(f"Cache clear failed: {e}")