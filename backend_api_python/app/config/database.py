"""DuckDB database configuration"""
import os

from app.utils.paths import get_data_dir, get_db_path


class MetaDuckDBConfig(type):
    """DuckDB configuration — single-file embedded database"""

    @property
    def DATA_DIR(cls) -> str:
        """Data directory path (overridable via AXIQUANT_DATA_DIR env var)"""
        return get_data_dir()

    @property
    def DB_PATH(cls) -> str:
        """Full path to the DuckDB database file"""
        env_path = os.getenv("DUCKDB_PATH", "").strip()
        if env_path:
            return env_path
        return get_db_path()

    @property
    def MEMORY_DB_PATH(cls) -> str:
        """Path to the agent session memory SQLite database"""
        return os.getenv("MEMORY_DB_PATH", "") or os.path.join(cls.DATA_DIR, "axiquant_memory.db")


class DuckDBConfig(metaclass=MetaDuckDBConfig):
    """DuckDB database configuration"""
    pass


# ── CacheConfig stub (Task 5 will remove the full Redis cache layer) ──
# Preserved here so app/utils/cache.py can still import it.
# Redis is permanently disabled; only in-memory caching remains.


class MetaCacheConfig(type):
    """In-memory cache configuration — Redis is disabled, TTLs kept for service use"""

    @property
    def ENABLED(cls):
        """Redis cache is permanently disabled; always returns False"""
        return False

    @property
    def DEFAULT_EXPIRE(cls):
        return int(os.getenv('CACHE_EXPIRE', 300))

    @property
    def KLINE_CACHE_TTL(cls):
        return {
            '1m': 5, '3m': 30, '5m': 60, '15m': 300,
            '30m': 300, '1H': 300, '4H': 300, '1D': 300,
            '1h': 300, '4h': 300, '1d': 300,
        }

    @property
    def ANALYSIS_CACHE_TTL(cls):
        return 3600

    @property
    def PRICE_CACHE_TTL(cls):
        return 10


class CacheConfig(metaclass=MetaCacheConfig):
    """Cache configuration — in-memory only (Redis removed)"""
    pass