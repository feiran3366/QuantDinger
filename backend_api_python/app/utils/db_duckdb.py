"""DuckDB 管理器 — 单文件数据库的连接、执行和 schema 初始化"""
import duckdb
from app.utils.paths import ensure_data_dirs, get_db_path


SCHEMA_SQL: list[str] = [
    # ── 用户 ──
    """CREATE TABLE IF NOT EXISTS qd_user (
        id              INTEGER PRIMARY KEY,
        username        VARCHAR NOT NULL UNIQUE,
        password_hash   VARCHAR NOT NULL,
        email           VARCHAR,
        role            VARCHAR DEFAULT 'user',
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 指标 ──
    """CREATE TABLE IF NOT EXISTS qd_indicator (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL REFERENCES qd_user(id),
        name            VARCHAR NOT NULL,
        code            VARCHAR NOT NULL,
        description     VARCHAR,
        category        VARCHAR,
        version         INTEGER DEFAULT 1,
        is_public       BOOLEAN DEFAULT false,
        downloads       INTEGER DEFAULT 0,
        rating          DOUBLE DEFAULT 0.0,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 策略 ──
    """CREATE TABLE IF NOT EXISTS qd_strategy (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL REFERENCES qd_user(id),
        name            VARCHAR NOT NULL,
        indicator_id    INTEGER REFERENCES qd_indicator(id),
        description     VARCHAR,
        symbols         VARCHAR,
        timeframe       VARCHAR,
        initial_capital DOUBLE DEFAULT 100000.0,
        position_ratio  DOUBLE DEFAULT 1.0,
        stop_loss_pct   DOUBLE DEFAULT 0.0,
        status          VARCHAR DEFAULT 'draft',
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 回测结果 ──
    """CREATE TABLE IF NOT EXISTS qd_backtest_result (
        id                  INTEGER PRIMARY KEY,
        strategy_id         INTEGER NOT NULL REFERENCES qd_strategy(id),
        indicator_id        INTEGER REFERENCES qd_indicator(id),
        symbol              VARCHAR NOT NULL,
        exchange            VARCHAR,
        start_date          TIMESTAMP,
        end_date            TIMESTAMP,
        timeframe           VARCHAR,
        initial_capital     DOUBLE,
        total_return_pct    DOUBLE,
        annualized_return_pct DOUBLE,
        max_drawdown_pct    DOUBLE,
        sharpe_ratio        DOUBLE,
        win_rate            DOUBLE,
        total_trades        INTEGER,
        profit_trades       INTEGER,
        loss_trades         INTEGER,
        trades_json         VARCHAR,
        equity_curve_json   VARCHAR,
        indicators_json     VARCHAR,
        created_at          TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 市场数据 ──
    """CREATE TABLE IF NOT EXISTS qd_market_data (
        symbol      VARCHAR NOT NULL,
        exchange    VARCHAR NOT NULL,
        date        TIMESTAMP NOT NULL,
        timeframe   VARCHAR NOT NULL,
        open        DOUBLE,
        high        DOUBLE,
        low         DOUBLE,
        close       DOUBLE,
        volume      DOUBLE,
        turnover    DOUBLE,
        source      VARCHAR,
        fetched_at  TIMESTAMP DEFAULT current_timestamp,
        PRIMARY KEY (symbol, exchange, date, timeframe)
    )""",
    # ── 配置 ──
    """CREATE TABLE IF NOT EXISTS qd_config (
        key         VARCHAR PRIMARY KEY,
        value       VARCHAR,
        category    VARCHAR,
        description VARCHAR,
        created_at  TIMESTAMP DEFAULT current_timestamp,
        updated_at  TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── Agent 会话 ──
    """CREATE TABLE IF NOT EXISTS qd_agent_session (
        id          INTEGER PRIMARY KEY,
        user_id     INTEGER NOT NULL REFERENCES qd_user(id),
        title       VARCHAR,
        summary     VARCHAR,
        model       VARCHAR,
        total_tokens INTEGER DEFAULT 0,
        created_at  TIMESTAMP DEFAULT current_timestamp,
        updated_at  TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── Agent 消息 ──
    """CREATE TABLE IF NOT EXISTS qd_agent_message (
        id          INTEGER PRIMARY KEY,
        session_id  INTEGER NOT NULL REFERENCES qd_agent_session(id),
        role        VARCHAR NOT NULL,
        content     VARCHAR,
        tool_name   VARCHAR,
        tool_result VARCHAR,
        tokens      INTEGER DEFAULT 0,
        created_at  TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 模拟策略 ──
    """CREATE TABLE IF NOT EXISTS qd_sim_strategy (
        id                  INTEGER PRIMARY KEY,
        user_id             INTEGER NOT NULL REFERENCES qd_user(id),
        strategy_id         INTEGER REFERENCES qd_strategy(id),
        indicator_id        INTEGER REFERENCES qd_indicator(id),
        symbol              VARCHAR NOT NULL,
        exchange            VARCHAR,
        initial_capital     DOUBLE DEFAULT 100000.0,
        position_ratio      DOUBLE DEFAULT 1.0,
        stop_loss_pct       DOUBLE DEFAULT 0.0,
        timeframe           VARCHAR,
        notification_config VARCHAR,
        status              VARCHAR DEFAULT 'stopped',
        created_at          TIMESTAMP DEFAULT current_timestamp,
        started_at          TIMESTAMP,
        stopped_at          TIMESTAMP
    )""",
    # ── 模拟交易 ──
    """CREATE TABLE IF NOT EXISTS qd_sim_trade (
        id              INTEGER PRIMARY KEY,
        sim_strategy_id INTEGER NOT NULL REFERENCES qd_sim_strategy(id),
        symbol          VARCHAR NOT NULL,
        trade_type      VARCHAR NOT NULL,
        price           DOUBLE NOT NULL,
        amount          DOUBLE NOT NULL,
        signal_type     VARCHAR,
        signal_time     TIMESTAMP,
        executed_at     TIMESTAMP DEFAULT current_timestamp,
        commission      DOUBLE DEFAULT 0.0,
        slippage_pct    DOUBLE DEFAULT 0.0,
        note            VARCHAR
    )""",
    # ── 模拟持仓快照 ──
    """CREATE TABLE IF NOT EXISTS qd_sim_position_snapshot (
        id                  INTEGER PRIMARY KEY,
        sim_strategy_id     INTEGER NOT NULL REFERENCES qd_sim_strategy(id),
        date                TIMESTAMP NOT NULL,
        total_value         DOUBLE,
        cash                DOUBLE,
        positions_json      VARCHAR,
        daily_return_pct    DOUBLE,
        cumulative_return_pct DOUBLE,
        max_drawdown_pct    DOUBLE,
        unrealized_pnl      DOUBLE
    )""",
    # ── 信号通知 ──
    """CREATE TABLE IF NOT EXISTS qd_signal_notification (
        id                      INTEGER PRIMARY KEY,
        sim_strategy_id         INTEGER NOT NULL REFERENCES qd_sim_strategy(id),
        signal_type             VARCHAR NOT NULL,
        signal_time             TIMESTAMP NOT NULL,
        notification_channel    VARCHAR,
        notification_content    VARCHAR,
        notification_status     VARCHAR DEFAULT 'pending',
        webhook_response        VARCHAR,
        created_at              TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 订阅 ──
    """CREATE TABLE IF NOT EXISTS qd_subscription (
        id          INTEGER PRIMARY KEY,
        user_id     INTEGER NOT NULL REFERENCES qd_user(id),
        plan        VARCHAR NOT NULL,
        status      VARCHAR DEFAULT 'active',
        expires_at  TIMESTAMP,
        created_at  TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 默认管理员 ──
    """INSERT INTO qd_user (id, username, password_hash, role)
       VALUES (1, 'admin', 'PLACEHOLDER_HASH_TO_BE_REPLACED', 'admin')
       ON CONFLICT (id) DO NOTHING""",
]


class DuckDBManager:
    """DuckDB 单例管理器 — 类方法接口，进程级共享连接配置"""

    _db_path: str | None = None

    @classmethod
    def init(cls, db_path: str | None = None) -> None:
        """初始化数据库路径。若未提供则使用默认路径并确保数据目录存在。"""
        if db_path is not None:
            cls._db_path = db_path
        else:
            ensure_data_dirs()
            cls._db_path = get_db_path()

    @classmethod
    def connect(cls) -> duckdb.DuckDBPyConnection:
        """打开 DuckDB 连接。若尚未 init 则自动初始化到默认路径。"""
        if cls._db_path is None:
            cls.init()
        return duckdb.connect(cls._db_path)

    @classmethod
    def execute(cls, sql: str, params: list | None = None) -> list[tuple]:
        """执行查询并返回所有行 (fetchall)。"""
        conn = cls.connect()
        try:
            if params is not None:
                result = conn.execute(sql, params).fetchall()
            else:
                result = conn.execute(sql).fetchall()
            return result
        finally:
            conn.close()

    @classmethod
    def execute_one(cls, sql: str, params: list | None = None) -> tuple | None:
        """执行查询并返回单行 (fetchone)。"""
        conn = cls.connect()
        try:
            if params is not None:
                result = conn.execute(sql, params).fetchone()
            else:
                result = conn.execute(sql).fetchone()
            return result
        finally:
            conn.close()

    @classmethod
    def execute_insert(cls, sql: str, params: list | None = None) -> None:
        """执行写入操作 (INSERT/UPDATE/DELETE) 不返回结果。"""
        conn = cls.connect()
        try:
            if params is not None:
                conn.execute(sql, params)
            else:
                conn.execute(sql)
        finally:
            conn.close()

    @classmethod
    def init_schema(cls) -> None:
        """运行全部 SCHEMA_SQL 语句，创建表和默认数据。"""
        for stmt in SCHEMA_SQL:
            cls.execute_insert(stmt)