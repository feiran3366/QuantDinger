# Axi Quant Phase 1A — DuckDB 基础迁移实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 Axi Quant 后端从 PostgreSQL + Redis 迁移到 DuckDB（嵌入式单文件数据库），去除缓存层

**Architecture:** DuckDB 单文件数据库替代 PostgreSQL 服务器，所有数据读写直接走 DuckDB，无中间缓存层。DuckDBManager 轻量连接管理器替代 psycopg2 连接池。

**Tech Stack:** DuckDB (Python SDK), Flask 3

**Design Spec:** `docs/superpowers/specs/2026-05-23-axiquant-duckdb-migration.md`

---

## 文件结构

### 新增文件
- `backend_api_python/app/utils/db_duckdb.py` — DuckDBManager 连接管理器 + init_schema
- `backend_api_python/app/utils/paths.py` — 数据目录路径管理

### 修改文件
- `backend_api_python/app/utils/db.py` — 重写为 DuckDB 适配层
- `backend_api_python/app/utils/db_postgres.py` — 标记为废弃，后续 Phase 1B 移除
- `backend_api_python/app/__init__.py` — Flask app factory，移除 PG/Redis 初始化
- `backend_api_python/app/config/database.py` — 重写为 DuckDB 配置
- `backend_api_python/app/config/settings.py` — 移除 PG/Redis 相关配置
- `backend_api_python/requirements.txt` — 移除 psycopg2/redis，添加 duckdb
- `backend_api_python/env.example` — 移除 PG/Redis 相关变量，添加 AXIQUANT_DATA_DIR
- `backend_api_python/run.py` — 移除 PG/Redis 启动逻辑，添加 DuckDB 初始化
- `backend_api_python/migrations/init.sql` — 标记为废弃（Phase 1B 移除）
- `backend_api_python/tests/conftest.py` — 测试配置改为 DuckDB

### 后续批量替换（所有使用 psycopg2/Redis 的文件）
- 所有 `app/routes/*.py` 中的 SQL 语法替换
- 所有 `app/services/*.py` 中的 SQL 语法替换
- 所有使用 `app/utils/cache.py` 的文件改为直接 DuckDB 查询

---

## Task 1: 安装 DuckDB + 创建数据目录路径管理

**Files:**
- Modify: `backend_api_python/requirements.txt`
- Create: `backend_api_python/app/utils/paths.py`
- Test: `backend_api_python/tests/test_paths.py`

- [ ] **Step 1: 在 requirements.txt 中添加 duckdb，移除 psycopg2 和 redis**

打开 `backend_api_python/requirements.txt`，添加 `duckdb` 行，移除 `psycopg2-binary` 和 `redis` 行。

- [ ] **Step 2: 创建 paths.py — 数据目录路径管理**

```python
"""Axi Quant 数据目录路径管理"""
import os
import sys
import platform


def get_data_dir() -> str:
    """获取数据目录路径"""
    env_dir = os.getenv("AXIQUANT_DATA_DIR")
    if env_dir:
        return env_dir

    system = platform.system()
    if system == "Darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif system == "Windows":
        base = os.getenv("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.expanduser("~/.local/share")

    return os.path.join(base, "AxiQuant")


def get_db_path() -> str:
    """获取 DuckDB 主数据库路径"""
    return os.path.join(get_data_dir(), "axiquant.duckdb")


def get_memory_db_path() -> str:
    """获取 Agent 会话记忆 SQLite 路径"""
    return os.path.join(get_data_dir(), "axiquant_memory.db")


def get_logs_dir() -> str:
    """获取日志目录"""
    return os.path.join(get_data_dir(), "logs")


def get_exports_dir() -> str:
    """获取导出文件目录"""
    return os.path.join(get_data_dir(), "exports")


def get_uploads_dir() -> str:
    """获取上传文件目录"""
    return os.path.join(get_data_dir(), "uploads")


def ensure_data_dirs() -> None:
    """确保所有数据目录存在"""
    for dir_path in [get_data_dir(), get_logs_dir(), get_exports_dir(), get_uploads_dir()]:
        os.makedirs(dir_path, exist_ok=True)
```

- [ ] **Step 3: 创建 test_paths.py — 路径管理测试**

```python
"""测试 paths.py"""
import os
import tempfile
from app.utils.paths import get_data_dir, get_db_path, ensure_data_dirs


def test_get_data_dir_from_env():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["AXIQUANT_DATA_DIR"] = tmpdir
        assert get_data_dir() == tmpdir
        os.environ.pop("AXIQUANT_DATA_DIR", None)


def test_get_db_path():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["AXIQUANT_DATA_DIR"] = tmpdir
        expected = os.path.join(tmpdir, "axiquant.duckdb")
        assert get_db_path() == expected
        os.environ.pop("AXIQUANT_DATA_DIR", None)


def test_ensure_data_dirs():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["AXIQUANT_DATA_DIR"] = tmpdir
        ensure_data_dirs()
        assert os.path.isdir(tmpdir)
        assert os.path.isdir(os.path.join(tmpdir, "logs"))
        assert os.path.isdir(os.path.join(tmpdir, "exports"))
        assert os.path.isdir(os.path.join(tmpdir, "uploads"))
        os.environ.pop("AXIQUANT_DATA_DIR", None)
```

- [ ] **Step 4: 运行测试验证**

```bash
cd backend_api_python && pip install duckdb && pytest tests/test_paths.py -v
```

Expected: 3 tests PASS

- [ ] **Step 5: 提交**

```bash
git add backend_api_python/requirements.txt backend_api_python/app/utils/paths.py backend_api_python/tests/test_paths.py
git commit -m "feat: add DuckDB dependency and data directory path management"
```

---

## Task 2: 创建 DuckDBManager + init_schema

**Files:**
- Create: `backend_api_python/app/utils/db_duckdb.py`
- Test: `backend_api_python/tests/test_duckdb_manager.py`

- [ ] **Step 1: 创建 db_duckdb.py — DuckDBManager + init_schema**

```python
"""DuckDB 连接管理器和 schema 初始化"""
import duckdb
import os
from app.utils.paths import get_db_path, ensure_data_dirs

# DuckDB schema 定义（保留核心业务表，不含加密货币）
SCHEMA_SQL = [
    # 用户
    """CREATE TABLE IF NOT EXISTS qd_user (
        id INTEGER PRIMARY KEY,
        username VARCHAR(50) NOT NULL UNIQUE,
        password_hash VARCHAR(200) NOT NULL,
        email VARCHAR(100),
        role VARCHAR(20) DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # 指标
    """CREATE TABLE IF NOT EXISTS qd_indicator (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        name VARCHAR(100) NOT NULL,
        code VARCHAR NOT NULL,
        description VARCHAR,
        category VARCHAR(50),
        version INTEGER DEFAULT 1,
        is_public BOOLEAN DEFAULT FALSE,
        downloads INTEGER DEFAULT 0,
        rating DOUBLE DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # 策略
    """CREATE TABLE IF NOT EXISTS qd_strategy (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        name VARCHAR(100) NOT NULL,
        indicator_id INTEGER NOT NULL,
        description VARCHAR,
        symbols VARCHAR,
        timeframe VARCHAR(10),
        initial_capital DOUBLE DEFAULT 100000,
        position_ratio DOUBLE DEFAULT 0.3,
        stop_loss_pct DOUBLE DEFAULT 0.05,
        status VARCHAR(10) DEFAULT 'draft',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # 回测结果
    """CREATE TABLE IF NOT EXISTS qd_backtest_result (
        id INTEGER PRIMARY KEY,
        strategy_id INTEGER NOT NULL,
        indicator_id INTEGER NOT NULL,
        symbol VARCHAR(20) NOT NULL,
        exchange VARCHAR(20) NOT NULL,
        start_date DATE NOT NULL,
        end_date DATE NOT NULL,
        timeframe VARCHAR(10),
        initial_capital DOUBLE,
        total_return_pct DOUBLE,
        annualized_return_pct DOUBLE,
        max_drawdown_pct DOUBLE,
        sharpe_ratio DOUBLE,
        win_rate DOUBLE,
        total_trades INTEGER,
        profit_trades INTEGER,
        loss_trades INTEGER,
        trades_json VARCHAR,
        equity_curve_json VARCHAR,
        indicators_json VARCHAR,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # 行情数据
    """CREATE TABLE IF NOT EXISTS qd_market_data (
        symbol VARCHAR(20) NOT NULL,
        exchange VARCHAR(20) NOT NULL,
        date DATE NOT NULL,
        timeframe VARCHAR(10) NOT NULL,
        open DOUBLE,
        high DOUBLE,
        low DOUBLE,
        close DOUBLE,
        volume DOUBLE,
        turnover DOUBLE,
        source VARCHAR(20),
        fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # 系统配置
    """CREATE TABLE IF NOT EXISTS qd_config (
        key VARCHAR(100) PRIMARY KEY,
        value VARCHAR NOT NULL,
        category VARCHAR(50),
        description VARCHAR,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # Agent 会话（Phase 2 使用，先建表）
    """CREATE TABLE IF NOT EXISTS qd_agent_session (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title VARCHAR(200),
        summary VARCHAR,
        model VARCHAR(50),
        total_tokens INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # Agent 消息（Phase 2 使用，先建表）
    """CREATE TABLE IF NOT EXISTS qd_agent_message (
        id INTEGER PRIMARY KEY,
        session_id INTEGER NOT NULL,
        role VARCHAR(20) NOT NULL,
        content VARCHAR NOT NULL,
        tool_name VARCHAR,
        tool_result VARCHAR,
        tokens INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # 模拟策略（Phase 3 使用，先建表）
    """CREATE TABLE IF NOT EXISTS qd_sim_strategy (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        strategy_id INTEGER NOT NULL,
        indicator_id INTEGER NOT NULL,
        symbol VARCHAR(20) NOT NULL,
        exchange VARCHAR(20) NOT NULL,
        initial_capital DOUBLE DEFAULT 100000,
        position_ratio DOUBLE DEFAULT 0.3,
        stop_loss_pct DOUBLE DEFAULT 0.05,
        timeframe VARCHAR(10) DEFAULT '1d',
        notification_config VARCHAR,
        status VARCHAR(10) DEFAULT 'paused',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        started_at TIMESTAMP,
        stopped_at TIMESTAMP
    )""",
    # 模拟交易记录（Phase 3 使用，先建表）
    """CREATE TABLE IF NOT EXISTS qd_sim_trade (
        id INTEGER PRIMARY KEY,
        sim_strategy_id INTEGER NOT NULL,
        symbol VARCHAR(20) NOT NULL,
        trade_type VARCHAR(10) NOT NULL,
        price DOUBLE NOT NULL,
        amount INTEGER NOT NULL,
        signal_type VARCHAR(50),
        signal_time TIMESTAMP,
        executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        commission DOUBLE DEFAULT 0,
        slippage_pct DOUBLE DEFAULT 0,
        note VARCHAR
    )""",
    # 模拟持仓快照（Phase 3 使用，先建表）
    """CREATE TABLE IF NOT EXISTS qd_sim_position_snapshot (
        id INTEGER PRIMARY KEY,
        sim_strategy_id INTEGER NOT NULL,
        date DATE NOT NULL,
        total_value DOUBLE NOT NULL,
        cash DOUBLE NOT NULL,
        positions_json VARCHAR,
        daily_return_pct DOUBLE,
        cumulative_return_pct DOUBLE,
        max_drawdown_pct DOUBLE,
        unrealized_pnl DOUBLE
    )""",
    # 信号推送记录（Phase 3 使用，先建表）
    """CREATE TABLE IF NOT EXISTS qd_signal_notification (
        id INTEGER PRIMARY KEY,
        sim_strategy_id INTEGER NOT NULL,
        signal_type VARCHAR(50) NOT NULL,
        signal_time TIMESTAMP NOT NULL,
        notification_channel VARCHAR(20),
        notification_content VARCHAR,
        notification_status VARCHAR(10),
        webhook_response VARCHAR,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # 会员/订阅（预留云端）
    """CREATE TABLE IF NOT EXISTS qd_subscription (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        plan VARCHAR(20),
        status VARCHAR(10),
        expires_at TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    # 创建默认用户
    """INSERT INTO qd_user (id, username, password_hash, email, role)
    SELECT 1, 'admin', 'pbkdf2:sha256:260000$placeholder$placeholderhash', 'admin@axiquant.local', 'user'
    WHERE NOT EXISTS (SELECT 1 FROM qd_user WHERE id = 1)""",
]


class DuckDBManager:
    """DuckDB 轻量连接管理器"""

    _db_path: str | None = None

    @classmethod
    def init(cls, db_path: str | None = None) -> None:
        cls._db_path = db_path or get_db_path()
        ensure_data_dirs()

    @classmethod
    def connect(cls) -> duckdb.DuckDBPyConnection:
        if cls._db_path is None:
            cls.init()
        return duckdb.connect(cls._db_path)

    @classmethod
    def execute(cls, sql: str, params: list | None = None) -> list:
        conn = cls.connect()
        try:
            if params:
                result = conn.execute(sql, params).fetchall()
            else:
                result = conn.execute(sql).fetchall()
            return result
        finally:
            conn.close()

    @classmethod
    def execute_one(cls, sql: str, params: list | None = None) -> tuple | None:
        conn = cls.connect()
        try:
            if params:
                result = conn.execute(sql, params).fetchone()
            else:
                result = conn.execute(sql).fetchone()
            return result
        finally:
            conn.close()

    @classmethod
    def execute_insert(cls, sql: str, params: list | None = None) -> None:
        conn = cls.connect()
        try:
            if params:
                conn.execute(sql, params)
            else:
                conn.execute(sql)
        finally:
            conn.close()

    @classmethod
    def init_schema(cls) -> None:
        """首次启动时创建所有表"""
        conn = cls.connect()
        try:
            for table_sql in SCHEMA_SQL:
                conn.execute(table_sql)
        finally:
            conn.close()
```

- [ ] **Step 2: 创建 test_duckdb_manager.py — DuckDBManager 测试**

```python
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
```

- [ ] **Step 3: 运行测试验证**

```bash
cd backend_api_python && pytest tests/test_duckdb_manager.py -v
```

Expected: 4 tests PASS

- [ ] **Step 4: 提交**

```bash
git add backend_api_python/app/utils/db_duckdb.py backend_api_python/tests/test_duckdb_manager.py
git commit -m "feat: add DuckDBManager with init_schema and all core tables"
```

---

## Task 3: 重写 db.py 为 DuckDB 适配层

**Files:**
- Modify: `backend_api_python/app/utils/db.py`
- Test: `backend_api_python/tests/test_db_adapter.py`

- [ ] **Step 1: 读取现有 db.py 了解接口**

读取 `backend_api_python/app/utils/db.py` 了解现有接口（get_db_connection, release_db_connection 等）。需要保持同样的接口风格，但底层改为 DuckDB。

- [ ] **Step 2: 重写 db.py — DuckDB 适配层**

将 db.py 重写为基于 DuckDBManager 的适配层，保持现有代码可以逐步迁移。关键改动：
- 所有 `%s` SQL 参数改为 `?`
- 连接池改为 DuckDBManager 直接连接
- 添加 `get_db()` 便捷函数返回 DuckDBManager 实例

```python
"""数据库适配层 — DuckDB"""
from app.utils.db_duckdb import DuckDBManager


def get_db():
    """获取 DuckDBManager 实例（替代原来的 get_db_connection）"""
    if DuckDBManager._db_path is None:
        DuckDBManager.init()
    return DuckDBManager


# 便捷函数（保持与旧代码的兼容接口风格）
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
```

- [ ] **Step 3: 创建 test_db_adapter.py — 适配层测试**

```python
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
    result = query_one("SELECT COUNT(*) FROM qd_user")
    assert result is not None


def test_query_all():
    result = query_all("SELECT * FROM qd_user")
    assert isinstance(result, list)


def test_execute_sql():
    execute_sql("INSERT INTO qd_config (key, value) VALUES (?, ?)", ["key1", "val1"])
    result = query_one("SELECT value FROM qd_config WHERE key = ?", ["key1"])
    assert result == ("val1",)


def test_get_db():
    db = get_db()
    assert db is not None
```

- [ ] **Step 4: 运行测试验证**

```bash
cd backend_api_python && pytest tests/test_db_adapter.py -v
```

Expected: 4 tests PASS

- [ ] **Step 5: 提交**

```bash
git add backend_api_python/app/utils/db.py backend_api_python/tests/test_db_adapter.py
git commit -m "feat: rewrite db.py as DuckDB adapter layer"
```

---

## Task 4: 修改 Flask app factory — 移除 PG/Redis 初始化

**Files:**
- Modify: `backend_api_python/app/__init__.py`
- Modify: `backend_api_python/app/config/database.py`
- Modify: `backend_api_python/app/config/settings.py`
- Modify: `backend_api_python/run.py`

- [ ] **Step 1: 读取现有 app/__init__.py 了解 Flask factory**

读取 `backend_api_python/app/__init__.py` 了解 create_app() 函数中的 PG 和 Redis 初始化逻辑。

- [ ] **Step 2: 重写 config/database.py 为 DuckDB 配置**

```python
"""DuckDB 数据库配置"""
import os
from app.utils.paths import get_db_path


class DatabaseConfig:
    """DuckDB 配置（替代 PostgreSQL 配置）"""

    @staticmethod
    def get_db_path() -> str:
        return os.getenv("AXIQUANT_DB_PATH", get_db_path())

    @staticmethod
    def get_data_dir() -> str:
        return os.getenv("AXIQUANT_DATA_DIR", "")
```

- [ ] **Step 3: 修改 settings.py — 移除 PG/Redis 相关配置项**

读取 `backend_api_python/app/config/settings.py`，移除所有 PostgreSQL 和 Redis 相关的配置项（DATABASE_URL、REDIS_URL 等），添加 AXIQUANT_DATA_DIR。

- [ ] **Step 4: 修改 app/__init__.py — Flask factory 改用 DuckDB**

读取 `backend_api_python/app/__init__.py`，修改 create_app() 函数：
- 移除 PostgreSQL 连接池初始化
- 移除 Redis 初始化
- 添加 DuckDB 初始化（调用 `init_db()`）
- 移除所有 `import redis` 和 `import psycopg2` 引用

- [ ] **Step 5: 修改 run.py — 移除 PG/Redis 启动逻辑**

读取 `backend_api_python/run.py`，移除 PostgreSQL/Redis 相关启动逻辑，添加 DuckDB 初始化调用。

- [ ] **Step 6: 运行 Flask 开发服务器验证启动**

```bash
cd backend_api_python && python run.py
```

Expected: Flask 正常启动在 port 5000，日志中无 PostgreSQL/Redis 相关输出。

- [ ] **Step 7: 提交**

```bash
git add backend_api_python/app/__init__.py backend_api_python/app/config/database.py backend_api_python/app/config/settings.py backend_api_python/run.py
git commit -m "feat: replace PostgreSQL/Redis init with DuckDB in Flask app factory"
```

---

## Task 5: 移除 Redis 缓存层

**Files:**
- Modify: `backend_api_python/app/utils/cache.py` — 清空 Redis 相关代码，标记为废弃
- Modify: 所有使用 Redis 的文件（需逐个查找和替换）

- [ ] **Step 1: 查找所有 Redis 使用点**

```bash
cd backend_api_python && grep -rn "redis\|cache_manager\|from app.utils.cache" app/ --include="*.py"
```

列出所有使用 Redis 或 cache.py 的文件和行号。

- [ ] **Step 2: 重写 cache.py 为 DuckDB 直查替代**

将 `app/utils/cache.py` 中的 Redis 缓存函数改为直接 DuckDB 查询。关键替代：
- 价格缓存 → `query_all("SELECT close FROM qd_market_data WHERE symbol=? AND date=?", [symbol, date])`
- 信号去重 → `query_one("SELECT id FROM qd_sim_trade WHERE sim_strategy_id=? AND signal_type=? AND signal_time=?", [...])`
- 会话缓存 → DuckDB `qd_agent_session` 查询

- [ ] **Step 3: 逐个替换所有 Redis 使用点**

对 Step 1 列出的每个文件，替换 Redis/cache 引用为 DuckDB 直查。每个文件改动：
- 移除 `import redis` 或 `from app.utils.cache import ...`
- 替换 Redis 操作为 `from app.utils.db import query_one, query_all, execute_sql`
- SQL 语法 `%s` → `?`

- [ ] **Step 4: 运行测试验证**

```bash
cd backend_api_python && pytest tests/ -v -k "not crypto"
```

Expected: 所有非加密货币相关测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend_api_python/app/utils/cache.py backend_api_python/app/ [所有修改的文件]
git commit -m "feat: remove Redis cache layer, replace with DuckDB direct queries"
```

---

## Task 6: SQL 语法批量替换 — psycopg2 %s → DuckDB ?

**Files:**
- Modify: 所有 `app/routes/*.py`
- Modify: 所有 `app/services/*.py`
- Modify: 所有 `app/utils/*.py`

- [ ] **Step 1: 查找所有 psycopg2 SQL 使用点**

```bash
cd backend_api_python && grep -rn "%s" app/routes/ app/services/ app/utils/ --include="*.py" | grep -v "__pycache__"
```

列出所有使用 `%s` SQL 参数的文件和行号。

- [ ] **Step 2: 批量替换 SQL 参数语法**

对所有包含 `%s` 的 SQL 语句，将 `%s` 替换为 `?`。这是一个大规模但机械性的替换。

使用脚本辅助：
```bash
cd backend_api_python
# 先用 grep 确认受影响的文件
grep -rl "%s" app/routes/ app/services/ app/utils/ --include="*.py" | grep -v __pycache__
```

对每个文件，逐个检查和替换 SQL 语句中的 `%s` → `?`。注意：
- 只替换 SQL 语句中的 `%s`，不替换 Python 字符串格式化中的 `%s`
- 确认参数传递从 tuple/list `[val1, val2]` 格式（psycopg2 用 `(val1, val2)` tuple，DuckDB 用 list）

- [ ] **Step 3: 替换连接池调用模式**

将所有 `get_db_connection()` / `release_db_connection()` 模式替换为 `query_one()` / `query_all()` / `execute_sql()` 模式：

旧模式：
```python
conn = get_db_connection()
cursor = conn.cursor()
cursor.execute("SELECT * FROM table WHERE id = %s", [user_id])
result = cursor.fetchone()
release_db_connection(conn)
```

新模式：
```python
result = query_one("SELECT * FROM table WHERE id = ?", [user_id])
```

- [ ] **Step 4: 运行测试验证**

```bash
cd backend_api_python && pytest tests/ -v -k "not crypto"
```

Expected: 所有非加密货币相关测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend_api_python/app/
git commit -m "feat: migrate all SQL from psycopg2 (%s) to DuckDB (?) syntax"
```

---

## Task 7: 更新 env.example 和配置文件

**Files:**
- Modify: `backend_api_python/env.example`
- Modify: `backend_api_python/gunicorn_config.py`（如有 Redis/PG 引用）

- [ ] **Step 1: 重写 env.example**

移除所有 PostgreSQL 和 Redis 环境变量，添加 DuckDB/AxiQuant 变量：

```bash
# Axi Quant 配置

# 数据目录（DuckDB 数据库文件所在目录）
AXIQUANT_DATA_DIR=

# 密钥（必须设置非默认值）
SECRET_KEY=your-secret-key-change-this

# 管理员账户
ADMIN_USER=admin
ADMIN_PASSWORD=admin123

# LLM 配置（Phase 2 使用）
LLM_PROVIDER=openai
LLM_API_KEY=
LLM_MODEL=gpt-4o
LLM_BASE_URL=

# 推送通知配置（Phase 3 使用）
WECHAT_WEBHOOK_URL=
FEISHU_WEBHOOK_URL=
DINGDING_WEBHOOK_URL=
```

- [ ] **Step 2: 检查 gunicorn_config.py 是否有 PG/Redis 引用**

读取 `backend_api_python/gunicorn_config.py`，如无相关引用则跳过。

- [ ] **Step 3: 提交**

```bash
git add backend_api_python/env.example
git commit -m "feat: update env.example for DuckDB/AxiQuant config"
```

---

## Task 8: 测试健康检查端点和基础 API

**Files:**
- Test: `backend_api_python/tests/test_health.py`
- Modify: `backend_api_python/tests/conftest.py`

- [ ] **Step 1: 更新 conftest.py 测试配置**

读取 `backend_api_python/tests/conftest.py`，将 PostgreSQL 测试配置改为 DuckDB 测试配置：

```python
"""测试配置 — DuckDB"""
import os
import tempfile
import pytest
from app.utils.db_duckdb import DuckDBManager


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """创建临时 DuckDB 数据库用于所有测试"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.duckdb")
        os.environ["AXIQUANT_DATA_DIR"] = tmpdir
        DuckDBManager.init(db_path)
        DuckDBManager.init_schema()
        yield
        DuckDBManager._db_path = None
        os.environ.pop("AXIQUANT_DATA_DIR", None)
```

- [ ] **Step 2: 运行健康检查测试**

```bash
cd backend_api_python && pytest tests/test_health.py -v
```

Expected: PASS

- [ ] **Step 3: 运行全部非加密测试**

```bash
cd backend_api_python && pytest tests/ -v -k "not crypto and not usdt and not moex and not htx"
```

Expected: 所有保留功能的测试 PASS

- [ ] **Step 4: 提交**

```bash
git add backend_api_python/tests/conftest.py
git commit -m "feat: update test config for DuckDB"
```

---

## 自审检查

1. **Spec coverage**: 对照 `docs/superpowers/specs/2026-05-23-axiquant-duckdb-migration.md`：
   - 连接方式变化 ✓ (Task 2, 3)
   - 数据目录 ✓ (Task 1)
   - DuckDB 特性利用（Parquet/CSV 导入）→ Phase 3 实现，不在 1A scope 内
   - 完整表结构 ✓ (Task 2 init_schema)
   - Redis 移除 ✓ (Task 5)
   - SQL 语法替换 ✓ (Task 6)
   - 配置文件更新 ✓ (Task 7)

2. **Placeholder scan**: 无 TBD/TODO/placeholder 步骤 ✓

3. **Type consistency**: DuckDBManager 方法签名在 Task 2 定义，Task 3 的 db.py 适配层引用同一签名 ✓