"""测试 DuckDBManager"""
import os
import tempfile
import pytest
from app.utils.db_duckdb import DuckDBManager


@pytest.fixture
def duckdb_mgr():
    """创建临时 DuckDB 实例"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.duckdb")
        DuckDBManager.init(db_path)
        DuckDBManager.init_schema()
        yield DuckDBManager
        DuckDBManager._db_path = None


def test_init_schema_creates_tables(duckdb_mgr):
    """验证 init_schema 创建核心表"""
    tables = duckdb_mgr.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'")
    table_names = [t[0] for t in tables]
    core_tables = ['qd_users', 'qd_config', 'qd_indicator_codes', 'qd_strategies_trading']
    for table in core_tables:
        assert table in table_names, f"Table {table} not found"


def test_execute_and_fetch(duckdb_mgr):
    """验证基本查询"""
    result = duckdb_mgr.execute("SELECT COUNT(*) FROM qd_users")
    assert len(result) == 1


def test_execute_insert_and_query(duckdb_mgr):
    """验证插入和查询"""
    duckdb_mgr.execute_insert(
        "INSERT INTO qd_config (key, value, category) VALUES (?, ?, ?)",
        ["test_key", "test_value", "test_cat"]
    )
    result = duckdb_mgr.execute_one("SELECT value FROM qd_config WHERE key = ?", ["test_key"])
    assert result == ("test_value",)


def test_default_user_created(duckdb_mgr):
    """验证默认用户被创建"""
    user = duckdb_mgr.execute_one("SELECT username FROM qd_users WHERE id = ?", [1])
    assert user == ("admin",)