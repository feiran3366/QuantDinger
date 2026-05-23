"""测试 db.py 适配层"""
import os
import tempfile
import pytest
from app.utils.db import get_db, query_one, query_all, execute_sql, init_db


@pytest.fixture(autouse=True)
def setup_test_db():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.duckdb")
        from app.utils.db_duckdb import DuckDBManager
        DuckDBManager.init(db_path)
        DuckDBManager.init_schema()
        yield
        DuckDBManager._db_path = None


def test_query_one():
    result = query_one("SELECT COUNT(*) FROM qd_users")
    assert result is not None


def test_query_all():
    result = query_all("SELECT * FROM qd_users")
    assert isinstance(result, list)


def test_execute_sql():
    execute_sql("INSERT INTO qd_config (key, value) VALUES (?, ?)", ["key1", "val1"])
    result = query_one("SELECT value FROM qd_config WHERE key = ?", ["key1"])
    assert result == ("val1",)


def test_get_db():
    db = get_db()
    assert db is not None