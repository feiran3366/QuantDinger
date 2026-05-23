"""
Admin user statistics service.

Powers the dashboard widgets in the user-manage page (User Management tab):
  * Headline KPIs (total / today / week / month / active / VIP / disabled)
  * 30-day daily-new-users + cumulative line
  * 14-day daily active users (DAU)

All queries are pure read-only. DuckDB-compatible SQL (no PG type casts).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List

from app.utils.db import query_one, query_all
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Dedicated tiny pool — we never run more than ~3 queries per request.
_executor = ThreadPoolExecutor(max_workers=3, thread_name_prefix="user-stats")


# ---------------------------------------------------------------------------
# SQL helpers
# ---------------------------------------------------------------------------

def _fetch_summary() -> Dict[str, Any]:
    """Headline numbers in a single round-trip.

    DuckDB supports COUNT(*) FILTER (WHERE ...) since v1.0.
    """
    sql = """
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE created_at >= CURRENT_DATE)
                AS today_new,
            COUNT(*) FILTER (
                WHERE created_at >= CURRENT_DATE - INTERVAL '1 day'
                  AND created_at <  CURRENT_DATE
            ) AS yesterday_new,
            COUNT(*) FILTER (WHERE created_at >= CURRENT_DATE - INTERVAL '6 days')
                AS week_new,
            COUNT(*) FILTER (WHERE created_at >= CURRENT_DATE - INTERVAL '29 days')
                AS month_new,
            COUNT(*) FILTER (WHERE last_login_at >= CURRENT_DATE)
                AS active_today,
            COUNT(*) FILTER (
                WHERE last_login_at >= CURRENT_DATE - INTERVAL '6 days'
            ) AS active_week,
            COUNT(*) FILTER (WHERE COALESCE(status, 'active') = 'disabled')
                AS disabled,
            COUNT(*) FILTER (WHERE vip_expires_at IS NOT NULL
                                  AND vip_expires_at > current_timestamp)
                AS vip_total,
            COUNT(*) FILTER (WHERE vip_expires_at IS NOT NULL
                                  AND vip_expires_at > current_timestamp
                                  AND vip_expires_at <= current_timestamp + INTERVAL '7 days')
                AS vip_expiring_7d
        FROM qd_users
    """
    row = query_one(sql)
    if row is None:
        return {}
    if isinstance(row, dict):
        return {k: int(v or 0) for k, v in row.items()}
    # tuple result
    col_names = ['total', 'today_new', 'yesterday_new', 'week_new', 'month_new',
                 'active_today', 'active_week', 'disabled', 'vip_total', 'vip_expiring_7d']
    return {col_names[i]: int(row[i] or 0) for i in range(len(row))}


def _fetch_growth(days: int = 30) -> List[Dict[str, Any]]:
    """Return a dense `days`-long series: [{date, new_users, cumulative}].

    DuckDB generate_series produces dates directly when using date inputs.
    """
    span = max(1, int(days)) - 1

    sql = """
        WITH series AS (
            SELECT generate_series(
                CURRENT_DATE - ? * INTERVAL '1 day',
                CURRENT_DATE,
                INTERVAL '1 day'
            ) AS d
        ),
        per_day AS (
            SELECT CAST(created_at AS DATE) AS d, COUNT(*) AS n
            FROM qd_users
            WHERE created_at >= CURRENT_DATE - ? * INTERVAL '1 day'
            GROUP BY CAST(created_at AS DATE)
        )
        SELECT
            CAST(s.d AS VARCHAR) AS date,
            COALESCE(p.n, 0)     AS new_users
        FROM series s
        LEFT JOIN per_day p ON p.d = s.d
        ORDER BY s.d
    """
    rows = query_all(sql, [span, span]) or []

    # Pre-compute the running total starting from the user count *before* the window
    base_sql = """
        SELECT COUNT(*) AS c
        FROM qd_users
        WHERE created_at < CURRENT_DATE - ? * INTERVAL '1 day'
    """
    base_row = query_one(base_sql, [span])
    cumulative = 0
    if base_row:
        cumulative = int(base_row.get('c') if isinstance(base_row, dict) else base_row[0])

    out: List[Dict[str, Any]] = []
    for r in rows:
        n = int(r.get('new_users') if isinstance(r, dict) else r[1] if len(r) > 1 else 0)
        cumulative += n
        date_val = r.get('date') if isinstance(r, dict) else r[0] if len(r) > 0 else ''
        out.append({
            'date': date_val,
            'new_users': n,
            'cumulative': cumulative,
        })
    return out


def _fetch_active_trend(days: int = 14) -> List[Dict[str, Any]]:
    """Daily active users (DAU) for the last `days` days based on last_login_at."""
    span = max(1, int(days)) - 1
    sql = """
        WITH series AS (
            SELECT generate_series(
                CURRENT_DATE - ? * INTERVAL '1 day',
                CURRENT_DATE,
                INTERVAL '1 day'
            ) AS d
        ),
        per_day AS (
            SELECT CAST(last_login_at AS DATE) AS d, COUNT(*) AS n
            FROM qd_users
            WHERE last_login_at IS NOT NULL
              AND last_login_at >= CURRENT_DATE - ? * INTERVAL '1 day'
            GROUP BY CAST(last_login_at AS DATE)
        )
        SELECT CAST(s.d AS VARCHAR) AS date,
               COALESCE(p.n, 0)     AS active_users
        FROM series s
        LEFT JOIN per_day p ON p.d = s.d
        ORDER BY s.d
    """
    rows = query_all(sql, [span, span]) or []
    return [{
        'date': r.get('date') if isinstance(r, dict) else r[0],
        'active_users': int(r.get('active_users') if isinstance(r, dict) else r[1] or 0)
    } for r in rows]


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def get_user_admin_stats() -> Dict[str, Any]:
    """Aggregate every widget the admin dashboard needs in one shot.

    Each section runs independently; a single failure degrades to a safe
    empty value rather than failing the whole request.
    """
    futures = {
        'summary':  _executor.submit(_fetch_summary),
        'growth':   _executor.submit(_fetch_growth, 30),
        'activity': _executor.submit(_fetch_active_trend, 14),
    }

    def _safe(name: str, default):
        try:
            return futures[name].result()
        except Exception as e:
            logger.warning(f"user-stats section '{name}' failed: {e}")
            return default

    return {
        'summary':  _safe('summary', {}),
        'growth':   _safe('growth', []),
        'activity': _safe('activity', []),
    }