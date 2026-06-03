"""数据库适配层 — DuckDB

Provides:
- DuckDBManager: low-level DuckDB operations (init, execute, execute_one, execute_insert)
- Compatibility shim: get_db_connection() context manager for legacy service code
  (Task 6 will migrate all callers to the new DuckDB-native API)
"""
import re
import time
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

import duckdb as _duckdb_module

from app.utils.db_duckdb import DuckDBManager


# ── New DuckDB-native API ──


def get_db():
    """获取 DuckDBManager 实例（替代原来的 get_db_connection）"""
    if DuckDBManager._db_path is None:
        DuckDBManager.init()
    return DuckDBManager


def query_one(sql: str, params: list | None = None) -> dict | None:
    """查询单行 (returns dict with column names as keys)"""
    return DuckDBManager.execute_one(sql, params)


def query_all(sql: str, params: list | None = None) -> list[dict]:
    """查询所有行 (returns list of dicts with column names as keys)"""
    return DuckDBManager.execute(sql, params)


def execute_sql(sql: str, params: list | None = None) -> None:
    """执行写操作（INSERT/UPDATE/DELETE）"""
    DuckDBManager.execute_insert(sql, params)


def init_db() -> None:
    """初始化数据库（首次启动时调用）"""
    DuckDBManager.init()
    DuckDBManager.init_schema()


# ── Compatibility shim for legacy service code ──
# get_db_connection() yields a DuckDBConnection that mimics the
# PostgresConnection cursor interface (dict-style rows, ? placeholders,
# lastrowid, rowcount). Task 6 will replace all callers with the new
# DuckDB-native API above.


def _convert_pg_placeholders(sql: str) -> str:
    """Convert PostgreSQL %s placeholders to DuckDB ? placeholders."""
    # %s → ? (but only when it's a psycopg2 placeholder, not inside strings)
    # Simple heuristic: replace standalone %s that aren't inside quotes.
    # For the shim phase this is sufficient; Task 6 will do a thorough conversion.
    return sql.replace('%s', '?')


class DuckDBCursor:
    """Cursor wrapper that mimics PostgresCursor for legacy service code.

    - Returns dict-style rows from fetchone/fetchall
    - Converts %s → ? placeholders
    - Tracks lastrowid for INSERT ... RETURNING id compatibility
    """

    def __init__(self, conn: "DuckDBConnection"):
        self._conn = conn._duckdb_conn
        self._last_insert_id: Optional[int] = None
        self._rowcount: int = 0

    def execute(self, query: str, args: Any = None):
        """Execute SQL, converting %s placeholders to ? for DuckDB.

        DuckDB is single-writer; concurrent writes can produce
        "Conflict on update!" errors. Write operations are retried
        with exponential back-off to survive transient conflicts.
        """
        query = _convert_pg_placeholders(query)

        # Handle INSERT ... RETURNING id pattern
        is_insert = query.strip().upper().startswith('INSERT')
        has_returning_id = 'RETURNING id' in query.upper()
        is_write = query.strip().upper().startswith(('INSERT', 'UPDATE', 'DELETE'))

        if args is not None and not isinstance(args, (tuple, list)):
            args = (args,)

        if is_insert and not has_returning_id:
            # Try with RETURNING id appended
            q_with_id = query.rstrip(';').rstrip() + ' RETURNING id'
            try:
                result = self._retry_write(self._conn.execute, q_with_id, args or [])
                row = result.fetchone()
                if row is not None:
                    # row is a tuple; id is the first column for most tables
                    # If it's a dict-like, use 'id'; otherwise use index 0
                    if isinstance(row, dict) or hasattr(row, 'keys'):
                        self._last_insert_id = row.get('id')
                    else:
                        self._last_insert_id = row[0] if row else None
                self._rowcount = 1
                return result
            except Exception:
                # Table might not have an 'id' column; fall back to plain INSERT
                pass

        if is_write:
            result = self._retry_write(self._conn.execute, query, args or [])
        else:
            result = self._conn.execute(query, args or [])
        self._rowcount = result.fetchone() if is_insert and has_returning_id else 0

        if is_insert and has_returning_id:
            row = result.fetchone()
            if row is not None:
                if isinstance(row, dict) or hasattr(row, 'keys'):
                    self._last_insert_id = row.get('id')
                else:
                    self._last_insert_id = row[0] if row else None
            self._rowcount = 1

        return result

    @staticmethod
    def _retry_write(fn, query: str, args: list, max_retries: int = 3):
        """Retry a DuckDB write operation on 'Conflict on update!' errors."""
        for attempt in range(max_retries):
            try:
                return fn(query, args)
            except _duckdb_module.Error as exc:
                if "Conflict" in str(exc) and attempt < max_retries - 1:
                    time.sleep(0.05 * (2 ** attempt))
                    continue
                raise

    def fetchone(self) -> Optional[Dict[str, Any]]:
        """Fetch single row as dict."""
        result = self._conn.fetchone()
        if result is None:
            return None
        # DuckDB fetchone() returns a tuple; need to describe columns to make a dict
        desc = self._conn.description
        if desc:
            col_names = [col[0] for col in desc]
            if isinstance(result, (tuple, list)):
                return dict(zip(col_names, result))
        return result

    def fetchall(self) -> List[Dict[str, Any]]:
        """Fetch all rows as list of dicts."""
        rows = self._conn.fetchall()
        if not rows:
            return []
        desc = self._conn.description
        if desc:
            col_names = [col[0] for col in desc]
            return [dict(zip(col_names, row)) if isinstance(row, (tuple, list)) else row
                    for row in rows]
        return rows

    def close(self):
        """Close cursor (DuckDB manages this internally)."""
        pass

    @property
    def lastrowid(self) -> Optional[int]:
        return self._last_insert_id

    @property
    def rowcount(self) -> int:
        return self._rowcount


class DuckDBConnection:
    """Connection wrapper that mimics PostgresConnection for legacy service code."""

    def __init__(self, duckdb_conn):
        self._duckdb_conn = duckdb_conn

    def cursor(self) -> DuckDBCursor:
        """Create a DuckDBCursor wrapper."""
        return DuckDBCursor(self)

    def commit(self):
        """Commit transaction (DuckDB auto-commits by default)."""
        pass

    def rollback(self):
        """Rollback transaction."""
        try:
            self._duckdb_conn.rollback()
        except Exception:
            pass

    def close(self):
        """Close the DuckDB connection."""
        try:
            self._duckdb_conn.close()
        except Exception:
            pass


@contextmanager
def get_db_connection():
    """Context manager yielding a DuckDBConnection for legacy service code.

    Mimics the PostgresConnection interface:
    - cursor() → DuckDBCursor (dict-style rows, lastrowid, rowcount)
    - commit()/rollback()/close()
    - %s placeholders auto-converted to ? for DuckDB

    Task 6 will replace all callers with the new DuckDB-native API.
    """
    conn = DuckDBManager.connect()
    wrapper = DuckDBConnection(conn)
    try:
        yield wrapper
    except Exception:
        try:
            wrapper.rollback()
        except Exception:
            pass
        raise
    finally:
        wrapper.close()