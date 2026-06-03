"""DuckDB 管理器 — 单文件数据库的连接、执行和 schema 初始化

Schema mirrors the PostgreSQL init.sql table names and columns so that
existing route SQL works after %s -> ? placeholder conversion only.
DuckDB-specific adjustments: SERIAL -> INTEGER PRIMARY KEY, JSONB -> VARCHAR,
DECIMAL -> DOUBLE, etc.
"""
import time
import duckdb
from app.utils.paths import ensure_data_dirs, get_db_path


SCHEMA_SQL: list[str] = [
    # ── 1. Users & Authentication ──
    """CREATE TABLE IF NOT EXISTS qd_users (
        id              INTEGER PRIMARY KEY,
        username        VARCHAR NOT NULL UNIQUE,
        password_hash   VARCHAR NOT NULL,
        email           VARCHAR UNIQUE,
        nickname        VARCHAR,
        avatar          VARCHAR DEFAULT '/avatar2.jpg',
        status          VARCHAR DEFAULT 'active',
        role            VARCHAR DEFAULT 'user',
        credits         DOUBLE DEFAULT 0,
        vip_expires_at  TIMESTAMP,
        vip_plan        VARCHAR DEFAULT '',
        vip_is_lifetime BOOLEAN DEFAULT false,
        vip_monthly_credits_last_grant TIMESTAMP,
        email_verified  BOOLEAN DEFAULT false,
        referred_by     INTEGER,
        notification_settings VARCHAR DEFAULT '',
        chart_templates VARCHAR DEFAULT '',
        timezone        VARCHAR DEFAULT '',
        token_version   INTEGER DEFAULT 1,
        last_login_at   TIMESTAMP,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 1.5. Credits Log ──
    """CREATE TABLE IF NOT EXISTS qd_credits_log (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL,
        action          VARCHAR NOT NULL,
        amount          DOUBLE NOT NULL,
        balance_after   DOUBLE NOT NULL,
        feature         VARCHAR DEFAULT '',
        reference_id    VARCHAR DEFAULT '',
        remark          VARCHAR DEFAULT '',
        operator_id     INTEGER,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 1.55. Membership Orders ──
    """CREATE TABLE IF NOT EXISTS qd_membership_orders (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL,
        plan            VARCHAR NOT NULL,
        price_usd       DOUBLE DEFAULT 0,
        status          VARCHAR DEFAULT 'paid',
        created_at      TIMESTAMP DEFAULT current_timestamp,
        paid_at         TIMESTAMP
    )""",
    # ── 1.6. OAuth States ──
    """CREATE TABLE IF NOT EXISTS qd_oauth_states (
        state           VARCHAR PRIMARY KEY,
        provider        VARCHAR NOT NULL,
        redirect        VARCHAR,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        expires_at      TIMESTAMP NOT NULL
    )""",
    # ── 1.6. Verification Codes ──
    """CREATE TABLE IF NOT EXISTS qd_verification_codes (
        id              INTEGER PRIMARY KEY,
        email           VARCHAR NOT NULL,
        code            VARCHAR NOT NULL,
        type            VARCHAR NOT NULL,
        expires_at      TIMESTAMP NOT NULL,
        used_at         TIMESTAMP,
        ip_address      VARCHAR,
        attempts        INTEGER DEFAULT 0,
        last_attempt_at TIMESTAMP,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 1.7. Login Attempts ──
    "CREATE SEQUENCE IF NOT EXISTS qd_login_attempts_id_seq START 1",
    """CREATE TABLE IF NOT EXISTS qd_login_attempts (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_login_attempts_id_seq'),
        identifier      VARCHAR NOT NULL,
        identifier_type VARCHAR NOT NULL,
        attempt_time    TIMESTAMP DEFAULT current_timestamp,
        success         BOOLEAN DEFAULT false,
        ip_address      VARCHAR,
        user_agent      VARCHAR
    )""",
    # ── 1.8. OAuth Links ──
    """CREATE TABLE IF NOT EXISTS qd_oauth_links (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL,
        provider        VARCHAR NOT NULL,
        provider_user_id VARCHAR NOT NULL,
        provider_email  VARCHAR,
        provider_name   VARCHAR,
        provider_avatar VARCHAR,
        access_token    VARCHAR,
        refresh_token   VARCHAR,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 1.9. Security Logs ──
    "CREATE SEQUENCE IF NOT EXISTS qd_security_logs_id_seq START 1",
    """CREATE TABLE IF NOT EXISTS qd_security_logs (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_security_logs_id_seq'),
        user_id         INTEGER,
        action          VARCHAR NOT NULL,
        ip_address      VARCHAR,
        user_agent      VARCHAR,
        details         VARCHAR,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 2. Trading Strategies ──
    """CREATE TABLE IF NOT EXISTS qd_strategies_trading (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        strategy_name   VARCHAR NOT NULL,
        strategy_type   VARCHAR DEFAULT 'IndicatorStrategy',
        market_category VARCHAR DEFAULT 'Crypto',
        execution_mode  VARCHAR DEFAULT 'signal',
        notification_config VARCHAR DEFAULT '',
        status          VARCHAR DEFAULT 'stopped',
        symbol          VARCHAR,
        timeframe       VARCHAR,
        initial_capital DOUBLE DEFAULT 1000,
        leverage        INTEGER DEFAULT 1,
        market_type     VARCHAR DEFAULT 'swap',
        exchange_config VARCHAR,
        indicator_config VARCHAR,
        trading_config  VARCHAR,
        ai_model_config VARCHAR,
        decide_interval INTEGER DEFAULT 300,
        strategy_group_id VARCHAR DEFAULT '',
        group_base_name VARCHAR DEFAULT '',
        strategy_mode   VARCHAR DEFAULT 'signal',
        strategy_code   VARCHAR DEFAULT '',
        last_rebalance_at TIMESTAMP,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 3. Strategy Positions ──
    """CREATE TABLE IF NOT EXISTS qd_strategy_positions (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        strategy_id     INTEGER,
        symbol          VARCHAR,
        side            VARCHAR,
        size            DOUBLE,
        entry_price     DOUBLE,
        current_price   DOUBLE,
        highest_price   DOUBLE DEFAULT 0,
        lowest_price    DOUBLE DEFAULT 0,
        unrealized_pnl  DOUBLE DEFAULT 0,
        pnl_percent     DOUBLE DEFAULT 0,
        equity          DOUBLE DEFAULT 0,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 4. Strategy Trades ──
    """CREATE TABLE IF NOT EXISTS qd_strategy_trades (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        strategy_id     INTEGER,
        symbol          VARCHAR,
        type            VARCHAR,
        price           DOUBLE,
        amount          DOUBLE,
        value           DOUBLE,
        commission      DOUBLE DEFAULT 0,
        commission_ccy  VARCHAR DEFAULT '',
        profit          DOUBLE DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 5. Pending Orders Queue ──
    """CREATE TABLE IF NOT EXISTS pending_orders (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        strategy_id     INTEGER,
        symbol          VARCHAR NOT NULL,
        signal_type     VARCHAR NOT NULL,
        signal_ts       BIGINT,
        market_type     VARCHAR DEFAULT 'swap',
        order_type      VARCHAR DEFAULT 'market',
        amount          DOUBLE DEFAULT 0,
        price           DOUBLE DEFAULT 0,
        execution_mode  VARCHAR DEFAULT 'signal',
        status          VARCHAR DEFAULT 'pending',
        priority        INTEGER DEFAULT 0,
        attempts        INTEGER DEFAULT 0,
        max_attempts    INTEGER DEFAULT 10,
        last_error      VARCHAR DEFAULT '',
        payload_json    VARCHAR DEFAULT '',
        dispatch_note   VARCHAR DEFAULT '',
        exchange_id     VARCHAR DEFAULT '',
        exchange_order_id VARCHAR DEFAULT '',
        exchange_response_json VARCHAR DEFAULT '',
        filled          DOUBLE DEFAULT 0,
        avg_price       DOUBLE DEFAULT 0,
        executed_at     TIMESTAMP,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp,
        processed_at    TIMESTAMP,
        sent_at         TIMESTAMP
    )""",
    # ── 6. Strategy Notifications ──
    """CREATE TABLE IF NOT EXISTS qd_strategy_notifications (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        strategy_id     INTEGER,
        symbol          VARCHAR DEFAULT '',
        signal_type     VARCHAR DEFAULT '',
        channels        VARCHAR DEFAULT '',
        title           VARCHAR DEFAULT '',
        message         VARCHAR DEFAULT '',
        payload_json    VARCHAR DEFAULT '',
        is_read         INTEGER DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 6b. Strategy Runtime Logs ──
    """CREATE TABLE IF NOT EXISTS qd_strategy_logs (
        id              INTEGER PRIMARY KEY,
        strategy_id     INTEGER NOT NULL,
        level           VARCHAR DEFAULT 'info',
        message         VARCHAR NOT NULL,
        timestamp       TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 7. Indicator Codes ──
    "CREATE SEQUENCE IF NOT EXISTS qd_indicator_codes_id_seq START 1",
    """CREATE TABLE IF NOT EXISTS qd_indicator_codes (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_indicator_codes_id_seq'),
        user_id         INTEGER NOT NULL DEFAULT 1,
        is_buy          INTEGER DEFAULT 0,
        end_time        BIGINT DEFAULT 1,
        name            VARCHAR NOT NULL DEFAULT '',
        code            VARCHAR,
        description     VARCHAR DEFAULT '',
        publish_to_community INTEGER DEFAULT 0,
        pricing_type    VARCHAR DEFAULT 'free',
        price           DOUBLE DEFAULT 0,
        is_encrypted    INTEGER DEFAULT 0,
        preview_image   VARCHAR DEFAULT '',
        vip_free        BOOLEAN DEFAULT false,
        createtime      BIGINT,
        updatetime      BIGINT,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp,
        purchase_count  INTEGER DEFAULT 0,
        avg_rating      DOUBLE DEFAULT 0,
        rating_count    INTEGER DEFAULT 0,
        view_count      INTEGER DEFAULT 0,
        review_status   VARCHAR DEFAULT 'approved',
        review_note     VARCHAR DEFAULT '',
        reviewed_at     TIMESTAMP,
        reviewed_by     INTEGER,
        source_indicator_id INTEGER,
        source_language  VARCHAR,
        name_i18n       VARCHAR,
        description_i18n VARCHAR,
        pinned          INTEGER DEFAULT 0
    )""",
    # ── 10. Watchlist ──
    "CREATE SEQUENCE IF NOT EXISTS qd_watchlist_id_seq START 1",
    """CREATE TABLE IF NOT EXISTS qd_watchlist (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_watchlist_id_seq'),
        user_id         INTEGER DEFAULT 1,
        market          VARCHAR NOT NULL,
        symbol          VARCHAR NOT NULL,
        name            VARCHAR DEFAULT '',
        pinned          INTEGER DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp,
        UNIQUE(user_id, market, symbol)
    )""",
    # ── 11. Analysis Tasks ──
    """CREATE TABLE IF NOT EXISTS qd_analysis_tasks (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER DEFAULT 1,
        market          VARCHAR NOT NULL,
        symbol          VARCHAR NOT NULL,
        model           VARCHAR DEFAULT '',
        language        VARCHAR DEFAULT 'en-US',
        status          VARCHAR DEFAULT 'completed',
        result_json     VARCHAR DEFAULT '',
        error_message   VARCHAR DEFAULT '',
        created_at      TIMESTAMP DEFAULT current_timestamp,
        completed_at    TIMESTAMP
    )""",
    # ── 12. Backtest Runs ──
    """CREATE TABLE IF NOT EXISTS qd_backtest_runs (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        indicator_id    INTEGER,
        strategy_id     INTEGER,
        strategy_name   VARCHAR DEFAULT '',
        run_type        VARCHAR DEFAULT 'indicator',
        market          VARCHAR NOT NULL DEFAULT '',
        symbol          VARCHAR NOT NULL DEFAULT '',
        timeframe       VARCHAR NOT NULL DEFAULT '',
        start_date      VARCHAR NOT NULL DEFAULT '',
        end_date        VARCHAR NOT NULL DEFAULT '',
        initial_capital DOUBLE DEFAULT 10000,
        commission      DOUBLE DEFAULT 0.001,
        slippage        DOUBLE DEFAULT 0,
        leverage        INTEGER DEFAULT 1,
        trade_direction VARCHAR DEFAULT 'long',
        strategy_config VARCHAR DEFAULT '',
        config_snapshot VARCHAR DEFAULT '',
        engine_version  VARCHAR DEFAULT '',
        code_hash       VARCHAR DEFAULT '',
        status          VARCHAR DEFAULT 'success',
        error_message   VARCHAR DEFAULT '',
        result_json     VARCHAR DEFAULT '',
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    """CREATE TABLE IF NOT EXISTS qd_backtest_trades (
        id              INTEGER PRIMARY KEY,
        run_id          INTEGER NOT NULL,
        user_id         INTEGER NOT NULL DEFAULT 1,
        strategy_id     INTEGER,
        trade_index     INTEGER DEFAULT 0,
        trade_time      VARCHAR DEFAULT '',
        trade_type      VARCHAR DEFAULT '',
        side            VARCHAR DEFAULT '',
        price           DOUBLE DEFAULT 0,
        amount          DOUBLE DEFAULT 0,
        profit          DOUBLE DEFAULT 0,
        balance         DOUBLE DEFAULT 0,
        reason          VARCHAR DEFAULT '',
        payload_json    VARCHAR DEFAULT '',
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    """CREATE TABLE IF NOT EXISTS qd_backtest_equity_points (
        id              INTEGER PRIMARY KEY,
        run_id          INTEGER NOT NULL,
        point_index     INTEGER DEFAULT 0,
        point_time      VARCHAR DEFAULT '',
        point_value     DOUBLE DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 13. Exchange Credentials ──
    """CREATE TABLE IF NOT EXISTS qd_exchange_credentials (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        name            VARCHAR DEFAULT '',
        exchange_id     VARCHAR NOT NULL,
        api_key_hint    VARCHAR DEFAULT '',
        encrypted_config VARCHAR NOT NULL,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 14. Manual Positions ──
    """CREATE TABLE IF NOT EXISTS qd_manual_positions (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        market          VARCHAR NOT NULL,
        symbol          VARCHAR NOT NULL,
        name            VARCHAR DEFAULT '',
        side            VARCHAR DEFAULT 'long',
        quantity        DOUBLE NOT NULL DEFAULT 0,
        entry_price     DOUBLE NOT NULL DEFAULT 0,
        entry_time      BIGINT,
        notes           VARCHAR DEFAULT '',
        tags            VARCHAR DEFAULT '',
        group_name      VARCHAR DEFAULT '',
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 15. Position Alerts ──
    """CREATE TABLE IF NOT EXISTS qd_position_alerts (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        position_id     INTEGER,
        market          VARCHAR DEFAULT '',
        symbol          VARCHAR DEFAULT '',
        alert_type      VARCHAR NOT NULL,
        threshold       DOUBLE NOT NULL DEFAULT 0,
        notification_config VARCHAR DEFAULT '',
        is_active       INTEGER DEFAULT 1,
        is_triggered    INTEGER DEFAULT 0,
        last_triggered_at TIMESTAMP,
        trigger_count   INTEGER DEFAULT 0,
        repeat_interval INTEGER DEFAULT 0,
        notes           VARCHAR DEFAULT '',
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 16. Position Monitors ──
    """CREATE TABLE IF NOT EXISTS qd_position_monitors (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL DEFAULT 1,
        name            VARCHAR DEFAULT '',
        position_ids    VARCHAR DEFAULT '',
        monitor_type    VARCHAR DEFAULT 'ai',
        config          VARCHAR DEFAULT '',
        notification_config VARCHAR DEFAULT '',
        is_active       INTEGER DEFAULT 1,
        last_run_at     TIMESTAMP,
        next_run_at     TIMESTAMP,
        last_result     VARCHAR DEFAULT '',
        run_count       INTEGER DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 17. Market Symbols ──
    "CREATE SEQUENCE IF NOT EXISTS qd_market_symbols_id_seq START 1",
    """CREATE TABLE IF NOT EXISTS qd_market_symbols (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_market_symbols_id_seq'),
        market          VARCHAR NOT NULL,
        symbol          VARCHAR NOT NULL,
        name            VARCHAR DEFAULT '',
        exchange        VARCHAR DEFAULT '',
        currency        VARCHAR DEFAULT '',
        is_active       INTEGER DEFAULT 1,
        is_hot          INTEGER DEFAULT 0,
        sort_order      INTEGER DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        UNIQUE(market, symbol)
    )""",
    # ── 19.5. Analysis Memory ──
    """CREATE TABLE IF NOT EXISTS qd_analysis_memory (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER,
        market          VARCHAR NOT NULL,
        symbol          VARCHAR NOT NULL,
        decision        VARCHAR NOT NULL,
        confidence      INTEGER DEFAULT 50,
        price_at_analysis DOUBLE,
        summary         VARCHAR,
        reasons         VARCHAR,
        scores          VARCHAR,
        indicators_snapshot VARCHAR,
        raw_result      VARCHAR,
        consensus_score DOUBLE,
        consensus_abs   DOUBLE,
        agreement_ratio DOUBLE,
        quality_multiplier DOUBLE,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        validated_at    TIMESTAMP,
        actual_outcome  VARCHAR,
        actual_return_pct DOUBLE,
        was_correct     BOOLEAN,
        user_feedback   VARCHAR,
        feedback_at     TIMESTAMP
    )""",
    # ── 21. Indicator Community ──
    """CREATE TABLE IF NOT EXISTS qd_indicator_purchases (
        id              INTEGER PRIMARY KEY,
        indicator_id    INTEGER NOT NULL,
        buyer_id        INTEGER NOT NULL,
        seller_id       INTEGER NOT NULL,
        price           DOUBLE NOT NULL DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    """CREATE TABLE IF NOT EXISTS qd_indicator_comments (
        id              INTEGER PRIMARY KEY,
        indicator_id    INTEGER NOT NULL,
        user_id         INTEGER NOT NULL,
        rating          INTEGER DEFAULT 5,
        content         VARCHAR DEFAULT '',
        parent_id       INTEGER,
        is_deleted      INTEGER DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── 30. Agent Gateway ──
    """CREATE TABLE IF NOT EXISTS qd_agent_tokens (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL,
        name            VARCHAR NOT NULL,
        token_prefix    VARCHAR NOT NULL,
        token_hash      VARCHAR NOT NULL,
        scopes          VARCHAR NOT NULL DEFAULT 'R',
        markets         VARCHAR NOT NULL DEFAULT '*',
        instruments     VARCHAR NOT NULL DEFAULT '*',
        paper_only      BOOLEAN DEFAULT true,
        rate_limit_per_min INTEGER NOT NULL DEFAULT 60,
        status          VARCHAR NOT NULL DEFAULT 'active',
        expires_at      TIMESTAMP,
        last_used_at    TIMESTAMP,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    """CREATE TABLE IF NOT EXISTS qd_agent_jobs (
        id              INTEGER PRIMARY KEY,
        job_id          VARCHAR NOT NULL UNIQUE,
        user_id         INTEGER NOT NULL,
        agent_token_id  INTEGER,
        kind            VARCHAR NOT NULL,
        status          VARCHAR NOT NULL DEFAULT 'queued',
        request         VARCHAR NOT NULL DEFAULT '{}',
        result          VARCHAR,
        error           VARCHAR,
        progress        VARCHAR,
        idempotency_key VARCHAR,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        started_at      TIMESTAMP,
        finished_at     TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS qd_agent_audit (
        id              INTEGER PRIMARY KEY,
        user_id         INTEGER NOT NULL,
        agent_token_id  INTEGER,
        agent_name      VARCHAR,
        route           VARCHAR NOT NULL,
        method          VARCHAR NOT NULL,
        scope_class     VARCHAR NOT NULL,
        status_code     INTEGER NOT NULL,
        idempotency_key VARCHAR,
        request_summary VARCHAR,
        response_summary VARCHAR,
        duration_ms     INTEGER,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    """CREATE TABLE IF NOT EXISTS qd_agent_paper_orders (
        id              INTEGER PRIMARY KEY,
        order_uid       VARCHAR NOT NULL UNIQUE,
        user_id         INTEGER NOT NULL,
        agent_token_id  INTEGER,
        market          VARCHAR NOT NULL,
        symbol          VARCHAR NOT NULL,
        side            VARCHAR NOT NULL,
        order_type      VARCHAR NOT NULL DEFAULT 'market',
        qty             DOUBLE NOT NULL,
        limit_price     DOUBLE,
        fill_price      DOUBLE,
        fill_value      DOUBLE,
        status          VARCHAR NOT NULL DEFAULT 'filled',
        note            VARCHAR,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── Agent Sessions & Messages ──
    # Sequences for auto-incrementing IDs (DuckDB does not have SERIAL)
    "CREATE SEQUENCE IF NOT EXISTS qd_agent_session_id_seq START 1",
    "CREATE SEQUENCE IF NOT EXISTS qd_agent_message_id_seq START 1",
    # ── Simulated Trading Sequences ──
    "CREATE SEQUENCE IF NOT EXISTS qd_sim_strategy_id_seq START 1",
    "CREATE SEQUENCE IF NOT EXISTS qd_sim_trade_id_seq START 1",
    "CREATE SEQUENCE IF NOT EXISTS qd_sim_position_snapshot_id_seq START 1",
    "CREATE SEQUENCE IF NOT EXISTS qd_signal_notification_id_seq START 1",
    """CREATE TABLE IF NOT EXISTS qd_agent_session (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_agent_session_id_seq'),
        user_id         INTEGER NOT NULL DEFAULT 1,
        title           VARCHAR NOT NULL DEFAULT '',
        model_provider  VARCHAR DEFAULT '',
        model_name      VARCHAR DEFAULT '',
        system_prompt   VARCHAR DEFAULT '',
        summary         VARCHAR DEFAULT '',
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    """CREATE TABLE IF NOT EXISTS qd_agent_message (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_agent_message_id_seq'),
        session_id      INTEGER NOT NULL,
        role            VARCHAR NOT NULL,
        content         VARCHAR,
        tool_name       VARCHAR DEFAULT '',
        tool_call_id    VARCHAR DEFAULT '',
        reasoning       VARCHAR DEFAULT '',
        token_count     INTEGER DEFAULT 0,
        created_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── Simulated Trading ──
    """CREATE TABLE IF NOT EXISTS qd_sim_strategy (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_sim_strategy_id_seq'),
        user_id         INTEGER NOT NULL DEFAULT 1,
        strategy_name   VARCHAR NOT NULL DEFAULT '',
        strategy_id     INTEGER NOT NULL,
        indicator_id    INTEGER NOT NULL,
        symbol          VARCHAR(20) NOT NULL,
        exchange        VARCHAR(20) NOT NULL DEFAULT 'a_share',
        initial_capital DOUBLE DEFAULT 100000,
        position_ratio  DOUBLE DEFAULT 0.3,
        stop_loss_pct   DOUBLE DEFAULT 0.05,
        timeframe       VARCHAR(10) DEFAULT '1d',
        notification_config VARCHAR DEFAULT '',
        status          VARCHAR(10) DEFAULT 'paused',
        created_at      TIMESTAMP DEFAULT current_timestamp,
        started_at      TIMESTAMP,
        stopped_at      TIMESTAMP,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    """CREATE TABLE IF NOT EXISTS qd_sim_trade (
        id              INTEGER PRIMARY KEY DEFAULT nextval('qd_sim_trade_id_seq'),
        sim_strategy_id INTEGER NOT NULL,
        symbol          VARCHAR(20) NOT NULL,
        trade_type      VARCHAR(10) NOT NULL,
        price           DOUBLE NOT NULL,
        amount          INTEGER NOT NULL,
        signal_type     VARCHAR(50) DEFAULT '',
        signal_time     TIMESTAMP,
        executed_at     TIMESTAMP DEFAULT current_timestamp,
        commission      DOUBLE DEFAULT 0,
        slippage_pct    DOUBLE DEFAULT 0,
        note            VARCHAR DEFAULT ''
    )""",
    """CREATE TABLE IF NOT EXISTS qd_sim_position_snapshot (
        id                      INTEGER PRIMARY KEY DEFAULT nextval('qd_sim_position_snapshot_id_seq'),
        sim_strategy_id         INTEGER NOT NULL,
        date                    DATE NOT NULL,
        total_value             DOUBLE NOT NULL,
        cash                    DOUBLE NOT NULL,
        positions_json          VARCHAR DEFAULT '',
        daily_return_pct        DOUBLE DEFAULT 0,
        cumulative_return_pct   DOUBLE DEFAULT 0,
        max_drawdown_pct        DOUBLE DEFAULT 0,
        unrealized_pnl          DOUBLE DEFAULT 0
    )""",
    """CREATE TABLE IF NOT EXISTS qd_signal_notification (
        id                  INTEGER PRIMARY KEY DEFAULT nextval('qd_signal_notification_id_seq'),
        sim_strategy_id     INTEGER NOT NULL,
        signal_type         VARCHAR(50) NOT NULL,
        signal_time         TIMESTAMP NOT NULL,
        notification_channel VARCHAR(20) DEFAULT '',
        notification_content VARCHAR DEFAULT '',
        notification_status  VARCHAR(10) DEFAULT 'pending',
        webhook_response     VARCHAR DEFAULT '',
        created_at           TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── Simulated Trading Indexes ──
    "CREATE INDEX IF NOT EXISTS idx_sim_strategy_user ON qd_sim_strategy(user_id, status)",
    "CREATE INDEX IF NOT EXISTS idx_sim_trade_strategy ON qd_sim_trade(sim_strategy_id, executed_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_sim_snapshot_strategy_date ON qd_sim_position_snapshot(sim_strategy_id, date)",
    "CREATE INDEX IF NOT EXISTS idx_signal_notif_strategy ON qd_signal_notification(sim_strategy_id, created_at DESC)",
    # ── Config ──
    """CREATE TABLE IF NOT EXISTS qd_config (
        key             VARCHAR PRIMARY KEY,
        value           VARCHAR,
        category        VARCHAR,
        description     VARCHAR,
        created_at      TIMESTAMP DEFAULT current_timestamp,
        updated_at      TIMESTAMP DEFAULT current_timestamp
    )""",
    # ── Kline bar cache ──
    """CREATE TABLE IF NOT EXISTS qd_kline_bars (
        market      VARCHAR NOT NULL,
        symbol      VARCHAR NOT NULL,
        timeframe   VARCHAR NOT NULL,
        time        INTEGER NOT NULL,
        open        DOUBLE NOT NULL,
        high        DOUBLE NOT NULL,
        low         DOUBLE NOT NULL,
        close       DOUBLE NOT NULL,
        volume      DOUBLE DEFAULT 0,
        PRIMARY KEY (market, symbol, timeframe, time)
    )""",
    """CREATE TABLE IF NOT EXISTS qd_kline_coverage (
        market      VARCHAR NOT NULL,
        symbol      VARCHAR NOT NULL,
        timeframe   VARCHAR NOT NULL,
        first_time  INTEGER,
        last_time   INTEGER,
        bar_count   INTEGER DEFAULT 0,
        last_fetch_at TIMESTAMP DEFAULT current_timestamp,
        PRIMARY KEY (market, symbol, timeframe)
    )""",
    # ── Default admin ──
    """INSERT INTO qd_users (id, username, password_hash, role)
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
    def execute(cls, sql: str, params: list | None = None) -> list[dict]:
        """执行查询并返回所有行 (fetchall) as dicts."""
        conn = cls.connect()
        try:
            if params is not None:
                res = conn.execute(sql, params)
            else:
                res = conn.execute(sql)
            rows = res.fetchall()
            desc = res.description
            if desc and rows:
                col_names = [col[0] for col in desc]
                return [dict(zip(col_names, row)) for row in rows]
            return rows
        finally:
            conn.close()

    @classmethod
    def execute_one(cls, sql: str, params: list | None = None) -> dict | None:
        """执行查询并返回单行 (fetchone) as dict."""
        conn = cls.connect()
        try:
            if params is not None:
                res = conn.execute(sql, params)
            else:
                res = conn.execute(sql)
            row = res.fetchone()
            if row is None:
                return None
            desc = res.description
            if desc:
                col_names = [col[0] for col in desc]
                return dict(zip(col_names, row))
            return row
        finally:
            conn.close()

    @classmethod
    def execute_insert(cls, sql: str, params: list | None = None, _max_retries: int = 3) -> None:
        """执行写入操作 (INSERT/UPDATE/DELETE) 不返回结果。

        DuckDB is single-writer, so concurrent writes can produce
        "Conflict on update!" errors. This method retries with a
        small exponential back-off to survive transient conflicts.
        """
        for attempt in range(_max_retries):
            conn = cls.connect()
            try:
                if params is not None:
                    conn.execute(sql, params)
                else:
                    conn.execute(sql)
                return
            except duckdb.Error as exc:
                err_msg = str(exc)
                if "Conflict" in err_msg and attempt < _max_retries - 1:
                    conn.close()
                    time.sleep(0.05 * (2 ** attempt))
                    continue
                raise
            finally:
                conn.close()

    @classmethod
    def init_schema(cls) -> None:
        """Run all SCHEMA_SQL statements, create tables and default data."""
        for stmt in SCHEMA_SQL:
            cls.execute_insert(stmt)

        # Default Agent LLM config (can be overridden via settings UI)
        _default_configs = [
            ('llm_provider', 'deepseek', 'agent'),
            ('llm_model', 'deepseek-chat', 'agent'),
        ]
        for key, value, category in _default_configs:
            # Upsert: only insert if not already present
            existing = cls.execute_one("SELECT key FROM qd_config WHERE key = ?", [key])
            if not existing:
                cls.execute_insert(
                    "INSERT INTO qd_config (key, value, category) VALUES (?, ?, ?)",
                    [key, value, category]
                )

        # Default simulated trading commission/slippage config
        _sim_defaults = [
            ('sim_commission_a_share_buy', '0.0003', 'sim_trading'),
            ('sim_commission_a_share_sell', '0.0003', 'sim_trading'),
            ('sim_stamp_duty_a_share', '0.001', 'sim_trading'),
            ('sim_slippage_a_share', '0.0005', 'sim_trading'),
            ('sim_commission_hk', '0.002', 'sim_trading'),
            ('sim_stamp_duty_hk', '0.001', 'sim_trading'),
            ('sim_slippage_hk', '0.001', 'sim_trading'),
            ('sim_commission_us_per_share', '0.005', 'sim_trading'),
            ('sim_commission_us_min', '1', 'sim_trading'),
            ('sim_slippage_us', '0.0005', 'sim_trading'),
        ]
        for key, value, category in _sim_defaults:
            existing = cls.execute_one("SELECT key FROM qd_config WHERE key = ?", [key])
            if not existing:
                cls.execute_insert(
                    "INSERT INTO qd_config (key, value, category) VALUES (?, ?, ?)",
                    [key, value, category]
                )

        # Migrate existing tables: ensure id columns have sequence defaults
        _seq_migrations = [
            ('qd_indicator_codes_id_seq', 'qd_indicator_codes'),
            ('qd_watchlist_id_seq', 'qd_watchlist'),
            ('qd_market_symbols_id_seq', 'qd_market_symbols'),
        ]
        for seq_name, table_name in _seq_migrations:
            try:
                cls.execute_insert(f"CREATE SEQUENCE IF NOT EXISTS {seq_name} START 1")
                max_id = cls.execute_one(f"SELECT COALESCE(MAX(id), 0) AS m FROM {table_name}")
                if max_id and max_id['m'] > 0:
                    cls.execute_insert(f"DROP SEQUENCE IF EXISTS {seq_name}")
                    cls.execute_insert(f"CREATE SEQUENCE {seq_name} START {max_id['m'] + 1}")
                cls.execute_insert(
                    f"ALTER TABLE {table_name} ALTER COLUMN id SET DEFAULT nextval('{seq_name}')"
                )
            except Exception:
                pass

        # Ensure unique constraint on watchlist
        try:
            cls.execute_insert(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_watchlist_user_market_symbol "
                "ON qd_watchlist (user_id, market, symbol)"
            )
        except Exception:
            pass

        # Ensure unique constraint on market_symbols
        try:
            cls.execute_insert(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_market_symbols_market_symbol "
                "ON qd_market_symbols (market, symbol)"
            )
        except Exception:
            pass