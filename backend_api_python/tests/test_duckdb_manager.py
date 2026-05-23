"""测试 DuckDBManager"""
import os
import tempfile
import pytest
from app.utils.db_duckdb import DuckDBManager, SCHEMA_SQL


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
    """验证 init_schema 创建所有表"""
    tables = duckdb_mgr.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'")
    table_names = [t[0] for t in tables]
    expected_tables = [
        'qd_user', 'qd_indicator', 'qd_strategy', 'qd_backtest_result',
        'qd_market_data', 'qd_config', 'qd_agent_session', 'qd_agent_message',
        'qd_sim_strategy', 'qd_sim_trade', 'qd_sim_position_snapshot',
        'qd_signal_notification', 'qd_subscription'
    ]
    for table in expected_tables:
        assert table in table_names, f"Table {table} not found"


def test_execute_and_fetch(duckdb_mgr):
    """验证基本查询"""
    result = duckdb_mgr.execute("SELECT COUNT(*) FROM qd_user")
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
    user = duckdb_mgr.execute_one("SELECT username FROM qd_user WHERE id = ?", [1])
    assert user == ("admin",)