# Axi Quant — DuckDB 迁移设计

> PostgreSQL → DuckDB 嵌入式单文件数据库
> 主文档：[总体设计](2026-05-23-axiquant-reform-main.md)

## 1. 迁移策略

不逐表迁移 PostgreSQL DDL。基于 Axi Quant 现有业务需求重新设计 DuckDB 表结构，同时利用 DuckDB 的分析特性优化查询。

**原则**：
- 所有数据读写直接走 DuckDB，无中间缓存层
- 单用户桌面场景，无需连接池、无需事务隔离优化
- DuckDB 列式存储天然适合时间序列数据（行情、回测、模拟交易）
- 直接读取 Parquet/CSV 文件（券商导出交割单无需预处理）

## 2. 连接方式变化

### 2.1 原方式（PostgreSQL）

```python
# psycopg2 + 连接池
from app.utils.db import get_db_connection, release_db_connection

def get_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM qd_user WHERE id = %s", [user_id])
    result = cursor.fetchone()
    release_db_connection(conn)
    return result
```

### 2.2 新方式（DuckDB）

```python
# duckdb 直接连接本地文件
import duckdb

DB_PATH = os.path.expanduser("~/Library/Application Support/AxiQuant/axiquant.duckdb")

def get_user(user_id):
    conn = duckdb.connect(DB_PATH)
    result = conn.execute("SELECT * FROM qd_user WHERE id = ?", [user_id]).fetchone()
    conn.close()
    return result
```

DuckDB 单文件连接开销极小（毫秒级），无需连接池管理。

### 2.3 全局连接管理器

为方便开发，提供轻量连接管理器（非连接池）：

```python
class DuckDBManager:
    _db_path: str

    @classmethod
    def init(cls, db_path: str):
        cls._db_path = db_path

    @classmethod
    def connect(cls) -> duckdb.DuckDBPyConnection:
        return duckdb.connect(cls._db_path)

    @classmethod
    def execute(cls, sql: str, params: list = None) -> list:
        conn = cls.connect()
        try:
            result = conn.execute(sql, params).fetchall()
            return result
        finally:
            conn.close()

    @classmethod
    def execute_one(cls, sql: str, params: list = None) -> tuple:
        conn = cls.connect()
        try:
            result = conn.execute(sql, params).fetchone()
            return result
        finally:
            conn.close()

    @classmethod
    def init_schema(cls):
        """首次启动时创建所有表"""
        conn = cls.connect()
        for table_sql in SCHEMA_SQL:
            conn.execute(table_sql)
        conn.close()
```

## 3. 数据目录

```
macOS:   ~/Library/Application Support/AxiQuant/
Windows: %APPDATA%/AxiQuant/
Linux:   ~/.local/share/AxiQuant/

内容：
  axiquant.duckdb        — 主数据库
  axiquant_memory.db     — Agent 会话记忆（SQLite FTS5）
  logs/                  — 应用日志
  exports/               — 用户导出文件（复盘报告、交割单等）
  uploads/               — 用户上传文件（财报、交割单等）
```

APP 首次启动时自动创建目录和数据库文件，无需用户配置。

## 4. 完整表结构

### 4.1 用户

```sql
CREATE TABLE qd_user (
    id INTEGER PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(200) NOT NULL,
    email VARCHAR(100),
    role VARCHAR(20) DEFAULT 'user',      -- 预留云端多用户，当前桌面单用户
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 4.2 指标

```sql
CREATE TABLE qd_indicator (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES qd_user(id),
    name VARCHAR(100) NOT NULL,
    code VARCHAR NOT NULL,                -- 指标 Python 代码
    description VARCHAR,
    category VARCHAR(50),                 -- 分类（技术/基本面/自定义等）
    version INTEGER DEFAULT 1,
    is_public BOOLEAN DEFAULT FALSE,      -- 是否公开到指标市场
    downloads INTEGER DEFAULT 0,
    rating DOUBLE DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 4.3 策略

```sql
CREATE TABLE qd_strategy (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES qd_user(id),
    name VARCHAR(100) NOT NULL,
    indicator_id INTEGER NOT NULL REFERENCES qd_indicator(id),
    description VARCHAR,
    status VARCHAR(10) DEFAULT 'draft',   -- draft / active / archived
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 4.4 回测结果

```sql
CREATE TABLE qd_backtest_result (
    id INTEGER PRIMARY KEY,
    strategy_id INTEGER NOT NULL REFERENCES qd_strategy(id),
    indicator_id INTEGER NOT NULL REFERENCES qd_indicator(id),
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(20) NOT NULL,         -- a_share / hk / us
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
    trades_json VARCHAR,                   -- JSON: 交易明细列表
    equity_curve_json VARCHAR,             -- JSON: 净值曲线数据点
    indicators_json VARCHAR,               -- JSON: 指标计算结果
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 4.5 模拟交易（详见模拟交易设计）

```sql
CREATE TABLE qd_sim_strategy (...);
CREATE TABLE qd_sim_trade (...);
CREATE TABLE qd_sim_position_snapshot (...);
CREATE TABLE qd_signal_notification (...);
```

详细结构见 [模拟交易设计](2026-05-23-axiquant-sim-trading.md) 第4节。

### 4.6 行情数据

```sql
CREATE TABLE qd_market_data (
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(20) NOT NULL,
    date DATE NOT NULL,
    timeframe VARCHAR(10) NOT NULL,        -- 1min / 5min / 1d
    open DOUBLE,
    high DOUBLE,
    low DOUBLE,
    close DOUBLE,
    volume DOUBLE,
    turnover DOUBLE,                       -- 成交额
    source VARCHAR(20),                    -- akshare / yfinance / mootdx
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (symbol, exchange, date, timeframe)
);
```

行情数据直接存 DuckDB，无中间缓存。同一天同一标的同一 timeframe 只获取一次，后续查询直接从 DuckDB 读取。

### 4.7 Agent 会话

```sql
CREATE TABLE qd_agent_session (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES qd_user(id),
    title VARCHAR(200),
    summary VARCHAR,                       -- 会话摘要
    model VARCHAR(50),                     -- 使用的 LLM 模型
    total_tokens INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE qd_agent_message (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES qd_agent_session(id),
    role VARCHAR(20) NOT NULL,             -- user / assistant / system / tool
    content VARCHAR NOT NULL,
    tool_name VARCHAR,                     -- 工具名（role=tool时）
    tool_result VARCHAR,                   -- 工具结果（role=tool时）
    tokens INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 4.8 系统配置

```sql
CREATE TABLE qd_config (
    key VARCHAR(100) PRIMARY KEY,
    value VARCHAR NOT NULL,                -- JSON 格式值
    category VARCHAR(50),                  -- 分类：llm / notification / trading / general
    description VARCHAR,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

存储 LLM 配置、推送通知配置、交易参数等。

### 4.9 会员/订阅（预留云端对接）

```sql
CREATE TABLE qd_subscription (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES qd_user(id),
    plan VARCHAR(20),                      -- free / pro / enterprise
    status VARCHAR(10),                    -- active / expired / cancelled
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

当前基于本地 DB 实现，预留云端服务对接接口。

## 5. DuckDB 特性利用

### 5.1 列式查询优势

行情数据、回测结果、模拟交易快照都是时间序列数据。DuckDB 列式存储天然适合：
- 只扫描需要的列（如只查 `close` 列计算移动平均）
- 范围查询高效（按日期区间过滤行情）
- 聚合查询快速（统计回测指标）

### 5.2 窗口函数

DuckDB 内置窗口函数，适合计算技术指标和统计指标：

```sql
-- 20日移动平均
SELECT symbol, date, close,
       AVG(close) OVER (PARTITION BY symbol ORDER BY date ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) as ma20
FROM qd_market_data
WHERE symbol = '600519' AND timeframe = '1d';

-- 每日收益率
SELECT date, total_value,
       (total_value - LAG(total_value) OVER (ORDER BY date)) / LAG(total_value) OVER (ORDER BY date) as daily_return
FROM qd_sim_position_snapshot
WHERE sim_strategy_id = 1;
```

### 5.3 直接读取外部文件

券商导出的交割单（CSV/Excel）可直接导入 DuckDB 分析，无需预处理：

```python
# 直接读取 CSV 交割单
conn = duckdb.connect(DB_PATH)
conn.execute("""
    CREATE OR REPLACE TABLE temp_broker_statement AS
    SELECT * FROM read_csv_auto('uploads/broker_statement.csv')
""")
# 分析交割单
result = conn.execute("""
    SELECT symbol, SUM(CASE WHEN type='buy' THEN amount ELSE -amount END) as net_position,
           SUM(profit_loss) as total_pnl
    FROM temp_broker_statement
    GROUP BY symbol
    ORDER BY total_pnl DESC
""").fetchall()
conn.close()
```

### 5.4 Parquet 导出

回测结果、模拟交易统计可导出为 Parquet 格式，方便用户二次分析：

```python
conn = duckdb.connect(DB_PATH)
conn.execute("""
    COPY qd_sim_trade TO 'exports/sim_trades.parquet' (FORMAT PARQUET)
""")
conn.close()
```

## 6. 去掉的表

所有加密货币相关表从原 Axi Quant PostgreSQL schema 中移除：
- 加密行情表
- 加密持仓表
- 交易所订单表
- 交易所账户表
- 加密交易记录表
- 等全部加密货币相关数据表