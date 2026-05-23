"""数据库适配层 — DuckDB"""
from app.utils.db_duckdb import DuckDBManager


def get_db():
    """获取 DuckDBManager 实例（替代原来的 get_db_connection）"""
    if DuckDBManager._db_path is None:
        DuckDBManager.init()
    return DuckDBManager


def query_one(sql: str, params: list | None = None) -> tuple | None:
    """查询单行"""
    return DuckDBManager.execute_one(sql, params)


def query_all(sql: str, params: list | None = None) -> list:
    """查询所有行"""
    return DuckDBManager.execute(sql, params)


def execute_sql(sql: str, params: list | None = None) -> None:
    """执行写操作（INSERT/UPDATE/DELETE）"""
    DuckDBManager.execute_insert(sql, params)


def init_db() -> None:
    """初始化数据库（首次启动时调用）"""
    DuckDBManager.init()
    DuckDBManager.init_schema()
