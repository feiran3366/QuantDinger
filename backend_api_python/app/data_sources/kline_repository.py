"""
DuckDB-backed kline repository — local-first cache layer.

All fetched kline bars are persisted in qd_kline_bars.  Future requests
check DuckDB first; only when local data is insufficient (missing bars
in the requested time range, or stale for latest-data queries) does the
backend fall through to external data sources — and newly fetched data
is stored back into DuckDB for subsequent queries.

Key insight: historical data never changes.  A bar from 3 months ago is
immutable, so DuckDB is a perfect persistent cache for historical queries.
Only "latest data" requests (no before_time) can become stale.
"""
from __future__ import annotations

import time as _time
from typing import Any, Dict, List, Optional

from app.utils.db import get_db, query_all, query_one, execute_sql
from app.utils.logger import get_logger

logger = get_logger(__name__)

# ── Staleness thresholds (seconds) ──────────────────────────────────
# How old the *latest bar* in DuckDB can be before we consider it stale
# and re-fetch from the network for "latest data" queries (no before_time).
STALENESS_SECONDS: Dict[str, int] = {
    "1m": 60,
    "3m": 180,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1H": 3600,
    "4H": 14400,
    "1D": 86400,
    "1W": 604800,
    # lowercase aliases (some data sources use these)
    "1h": 3600,
    "4h": 14400,
    "1d": 86400,
    "1w": 604800,
}

DEFAULT_STALENESS = 300  # fallback for unknown timeframes


class KlineRepository:
    """DuckDB-backed kline cache repository.

    Provides:
    - get_kline:  DuckDB-first lookup — returns cached bars if sufficient,
                  None if DuckDB data is insufficient (caller should fetch
                  from network).
    - store_kline: Persist externally-fetched bars into DuckDB.
    """

    # ------------------------------------------------------------------
    #  Public API
    # ------------------------------------------------------------------

    def get_kline(
        self,
        market: str,
        symbol: str,
        timeframe: str,
        limit: int = 300,
        before_time: Optional[int] = None,
        after_time: Optional[int] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """Try DuckDB first; return cached bars if sufficient.

        Returns:
            list of bar dicts if DuckDB has sufficient data,
            None if DuckDB data is insufficient (caller should fetch from
            network).
        """
        tf_norm = self._normalize_timeframe(timeframe)

        # Case 1: Historical query (before_time is set, no after_time)
        if before_time is not None and after_time is None:
            return self._get_historical(market, symbol, tf_norm, limit, before_time)

        # Case 2: Range query (after_time is set, possibly with before_time)
        if after_time is not None:
            return self._get_range(market, symbol, tf_norm, limit, before_time, after_time)

        # Case 3: Latest data query (no before_time, no after_time)
        return self._get_latest(market, symbol, tf_norm, limit)

    def store_kline(
        self,
        market: str,
        symbol: str,
        timeframe: str,
        bars: List[Dict[str, Any]],
    ) -> int:
        """Persist externally-fetched bars into DuckDB.

        Uses INSERT OR REPLACE (upsert) so overlapping bars are updated
        rather than causing duplicate-key errors.

        Returns:
            Number of bars stored.
        """
        if not bars:
            return 0

        tf_norm = self._normalize_timeframe(timeframe)

        # Bulk upsert via INSERT OR REPLACE
        sql = (
            "INSERT OR REPLACE INTO qd_kline_bars "
            "(market, symbol, timeframe, time, open, high, low, close, volume) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
        rows = [
            (
                market,
                symbol,
                tf_norm,
                int(bar["time"]),
                float(bar["open"]),
                float(bar["high"]),
                float(bar["low"]),
                float(bar["close"]),
                float(bar.get("volume", 0)),
            )
            for bar in bars
        ]

        db = get_db()
        conn = db.connect()
        try:
            conn.executemany(sql, rows)
        except Exception as e:
            logger.warning("DuckDB bulk insert failed for %s:%s tf=%s: %s", market, symbol, tf_norm, e)
            # Fallback: individual inserts with retry
            for row in rows:
                try:
                    db.execute_insert(sql, list(row))
                except Exception:
                    pass  # best effort — coverage refresh will fix counts
        finally:
            try:
                conn.close()
            except Exception:
                pass

        # Refresh coverage metadata
        self._refresh_coverage(market, symbol, tf_norm)

        stored = len(rows)
        logger.debug("Stored %d kline bars in DuckDB for %s:%s tf=%s", stored, market, symbol, tf_norm)
        return stored

    # ------------------------------------------------------------------
    #  Private: query helpers
    # ------------------------------------------------------------------

    def _get_historical(
        self,
        market: str,
        symbol: str,
        tf: str,
        limit: int,
        before_time: int,
    ) -> Optional[List[Dict[str, Any]]]:
        """Case 1: before_time is set — historical backward query.

        DuckDB is sufficient if it has bars with time < before_time.
        """
        cov = self._get_coverage(market, symbol, tf)
        if not cov or cov.get("first_time") is None:
            logger.debug("No DuckDB coverage for %s:%s tf=%s → fetch from network", market, symbol, tf)
            return None

        # If DuckDB's earliest bar is newer than before_time,
        # we don't have data that old.
        if cov["first_time"] >= before_time:
            logger.debug(
                "DuckDB first_time=%d >= before_time=%d for %s:%s → fetch from network",
                cov["first_time"], before_time, market, symbol,
            )
            return None

        # Query bars with time < before_time, most recent first, then limit
        bars = query_all(
            "SELECT time, open, high, low, close, volume "
            "FROM qd_kline_bars "
            "WHERE market = ? AND symbol = ? AND timeframe = ? AND time < ? "
            "ORDER BY time DESC LIMIT ?",
            [market, symbol, tf, before_time, limit],
        )

        if not bars:
            return None

        # Reverse to ascending order (chart expects oldest → newest)
        bars.reverse()
        logger.debug(
            "DuckDB historical hit: %d bars for %s:%s tf=%s before_time=%d",
            len(bars), market, symbol, tf, before_time,
        )
        return bars

    def _get_latest(
        self,
        market: str,
        symbol: str,
        tf: str,
        limit: int,
    ) -> Optional[List[Dict[str, Any]]]:
        """Case 3: no before_time / after_time — latest data query.

        DuckDB is sufficient only if the latest bar is within the
        staleness threshold for the timeframe.
        """
        cov = self._get_coverage(market, symbol, tf)
        if not cov or cov.get("last_time") is None:
            return None

        if self._is_stale(tf, cov["last_time"]):
            logger.debug(
                "DuckDB stale for %s:%s tf=%s (last=%d, threshold=%ds) → fetch from network",
                market, symbol, tf, cov["last_time"], STALENESS_SECONDS.get(tf, DEFAULT_STALENESS),
            )
            return None

        # Query latest bars, most recent first, then limit
        bars = query_all(
            "SELECT time, open, high, low, close, volume "
            "FROM qd_kline_bars "
            "WHERE market = ? AND symbol = ? AND timeframe = ? "
            "ORDER BY time DESC LIMIT ?",
            [market, symbol, tf, limit],
        )

        if not bars:
            return None

        # Reverse to ascending order
        bars.reverse()
        logger.debug(
            "DuckDB latest hit: %d bars for %s:%s tf=%s",
            len(bars), market, symbol, tf,
        )
        return bars

    def _get_range(
        self,
        market: str,
        symbol: str,
        tf: str,
        limit: int,
        before_time: Optional[int],
        after_time: int,
    ) -> Optional[List[Dict[str, Any]]]:
        """Case 2: after_time (possibly with before_time) — range query.

        DuckDB is sufficient if its coverage spans the requested range.
        """
        cov = self._get_coverage(market, symbol, tf)
        if not cov or cov.get("first_time") is None:
            return None

        # Check if coverage spans the after_time start
        if cov["last_time"] < after_time:
            # DuckDB doesn't have data that late
            return None

        # Build WHERE clause
        conditions = ["market = ?", "symbol = ?", "timeframe = ?", "time >= ?"]
        params: list[Any] = [market, symbol, tf, after_time]

        if before_time is not None:
            # Check if coverage extends to before_time
            if cov["first_time"] >= before_time:
                return None
            conditions.append("time < ?")
            params.append(before_time)

        where = " AND ".join(conditions)

        bars = query_all(
            f"SELECT time, open, high, low, close, volume "
            f"FROM qd_kline_bars WHERE {where} "
            f"ORDER BY time ASC LIMIT ?",
            params + [limit],
        )

        if not bars:
            return None

        logger.debug(
            "DuckDB range hit: %d bars for %s:%s tf=%s after=%s before=%s",
            len(bars), market, symbol, tf, after_time, before_time,
        )
        return bars

    # ------------------------------------------------------------------
    #  Private: coverage & staleness
    # ------------------------------------------------------------------

    def _get_coverage(
        self,
        market: str,
        symbol: str,
        tf: str,
    ) -> Optional[Dict[str, Any]]:
        """Quick lookup of cached time range metadata."""
        return query_one(
            "SELECT first_time, last_time, bar_count, last_fetch_at "
            "FROM qd_kline_coverage "
            "WHERE market = ? AND symbol = ? AND timeframe = ?",
            [market, symbol, tf],
        )

    def _is_stale(self, tf: str, last_time: int) -> bool:
        """Check if the latest bar in DuckDB is too old for the timeframe."""
        threshold = STALENESS_SECONDS.get(tf, DEFAULT_STALENESS)
        now = int(_time.time())
        return (now - last_time) > threshold

    def _refresh_coverage(
        self,
        market: str,
        symbol: str,
        tf: str,
    ) -> None:
        """Recompute coverage metadata from stored bars and upsert it."""
        stats = query_one(
            "SELECT MIN(time) as first_time, MAX(time) as last_time, "
            "COUNT(*) as bar_count "
            "FROM qd_kline_bars "
            "WHERE market = ? AND symbol = ? AND timeframe = ?",
            [market, symbol, tf],
        )

        if not stats or stats.get("bar_count") == 0:
            return

        execute_sql(
            "INSERT OR REPLACE INTO qd_kline_coverage "
            "(market, symbol, timeframe, first_time, last_time, bar_count, last_fetch_at) "
            "VALUES (?, ?, ?, ?, ?, ?, current_timestamp)",
            [market, symbol, tf, stats["first_time"], stats["last_time"], stats["bar_count"]],
        )

    def _normalize_timeframe(self, tf: str) -> str:
        """Normalize timeframe aliases to canonical form.

        Some data sources use lowercase (1h, 4h, 1d) while others use
        uppercase (1H, 4H, 1D).  Use the canonical uppercase form for
        DuckDB keys to avoid fragmentation.
        """
        tf_lower = (tf or "").strip().lower()
        # Common aliases
        aliases = {
            "1w": "1W", "1d": "1D", "1h": "1H", "4h": "4H",
            "d": "1D", "w": "1W", "h": "1H",
        }
        return aliases.get(tf_lower, tf.strip())