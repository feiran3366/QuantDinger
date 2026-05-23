"""DuckDB 初始化行为测试。

验证 DuckDBManager.init_schema 的行为：
1. idempotent — 多次调用不报错
2. 所有核心表被创建
3. 默认用户被插入
"""
import os
import tempfile
import pytest
from app.utils.db_duckdb import DuckDBManager


@pytest.fixture
def fresh_db():
    """创建全新 DuckDB 实例"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.duckdb")
        DuckDBManager.init(db_path)
        DuckDBManager.init_schema()
        yield DuckDBManager
        DuckDBManager._db_path = None


def test_init_schema_is_idempotent(fresh_db):
    """多次调用 init_schema 不报错"""
    fresh_db.init_schema()  # 第二次调用
    fresh_db.init_schema()  # 第三次调用
    # 所有表仍然存在
    tables = fresh_db.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'")
    assert len(tables) > 0


def test_core_tables_created(fresh_db):
    """验证核心业务表被创建"""
    tables = fresh_db.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'")
    table_names = [t[0] for t in tables]
    core = ['qd_users', 'qd_config', 'qd_indicator_codes', 'qd_strategies_trading']
    for name in core:
        assert name in table_names, f"Table {name} missing"


def test_default_admin_user_inserted(fresh_db):
    """验证默认管理员用户被创建"""
    user = fresh_db.execute_one("SELECT username, role FROM qd_users WHERE id = ?", [1])
    assert user is not None
    assert user[0] == "admin"


def test_init_db_creates_dirs_and_tables(tmp_path):
    """验证 init_db（来自 db.py 适配层）正确工作"""
    from app.utils.db import init_db
    os.environ["AXIQUANT_DATA_DIR"] = str(tmp_path)
    init_db()
    from app.utils.db import query_one
    result = query_one("SELECT COUNT(*) FROM qd_users")
    assert result is not None
    os.environ.pop("AXIQUANT_DATA_DIR", None)