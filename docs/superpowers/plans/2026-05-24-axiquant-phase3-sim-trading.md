# Phase 3: Simulated Trading System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace real trading with simulated trading — real market data + simulated order execution + signal push notifications for A-stock/HK/US markets.

**Architecture:** SimStrategyExecutor runs daemon threads per strategy. Each thread polls market data via data sources (akshare/mootdx/yfinance), computes indicator values, checks buy/sell conditions, executes simulated trades in DuckDB, and pushes notifications via webhook. Statistics computed via DuckDB analytical queries.

**Tech Stack:** Flask 3, DuckDB, akshare, mootdx, yfinance, httpx (for webhooks), threading

**Prerequisite:** Phase 1A + 1B + Phase 2 complete on branch `feat/phase1a-duckdb-migration`.

---

## Task 1: DuckDB Schema — Add 4 Sim Trading Tables + Sequences

**Files:**
- Modify: `backend_api_python/app/utils/db_duckdb.py` — add 4 sequences + 4 tables + default commission config

- [ ] **Step 1: Add sequences for sim trading IDs**

After the agent session/message sequences (line ~528), add:

```python
"CREATE SEQUENCE IF NOT EXISTS qd_sim_strategy_id_seq START 1",
"CREATE SEQUENCE IF NOT EXISTS qd_sim_trade_id_seq START 1",
"CREATE SEQUENCE IF NOT EXISTS qd_sim_position_snapshot_id_seq START 1",
"CREATE SEQUENCE IF NOT EXISTS qd_signal_notification_id_seq START 1",
```

- [ ] **Step 2: Add qd_sim_strategy table**

```python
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
```

- [ ] **Step 3: Add qd_sim_trade table**

```python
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
```

- [ ] **Step 4: Add qd_sim_position_snapshot table**

```python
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
```

- [ ] **Step 5: Add qd_signal_notification table**

```python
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
```

- [ ] **Step 6: Add default commission/slippage config to init_schema()**

In the `init_schema()` method, after inserting llm_provider/llm_model defaults, add:

```python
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
    existing = DuckDBManager.execute_one("SELECT key FROM qd_config WHERE key = ?", [key])
    if not existing:
        DuckDBManager.execute_insert(
            "INSERT INTO qd_config (key, value, category) VALUES (?, ?, ?)",
            [key, value, category]
        )
```

- [ ] **Step 7: Run tests**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

Expected: 325 passed

- [ ] **Step 8: Commit**

```bash
git add backend_api_python/app/utils/db_duckdb.py && git commit -m "feat: add sim trading DuckDB schema (4 tables + sequences + commission defaults)"
```

---

## Task 2: SimStrategyService — CRUD + Flask Routes

**Files:**
- Create: `backend_api_python/app/services/sim_strategy_service.py`
- Create: `backend_api_python/app/routes/sim_trading.py`
- Modify: `backend_api_python/app/routes/__init__.py` — register sim_trading_bp

- [ ] **Step 1: Create SimStrategyService**

`backend_api_python/app/services/sim_strategy_service.py`:

```python
"""Simulated strategy CRUD service — manages qd_sim_strategy records."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from app.utils.db import get_db_connection
from app.utils.db_duckdb import DuckDBManager

logger = logging.getLogger(__name__)


class SimStrategyService:
    """CRUD for simulated trading strategy instances."""

    @staticmethod
    def create(
        user_id: int = 1,
        strategy_name: str = "",
        strategy_id: int = 0,
        indicator_id: int = 0,
        symbol: str = "",
        exchange: str = "a_share",
        initial_capital: float = 100000,
        position_ratio: float = 0.3,
        stop_loss_pct: float = 0.05,
        timeframe: str = "1d",
        notification_config: str = "",
    ) -> int:
        """Create a simulated strategy instance. Returns the new ID."""
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "INSERT INTO qd_sim_strategy "
                "(user_id, strategy_name, strategy_id, indicator_id, symbol, exchange, "
                "initial_capital, position_ratio, stop_loss_pct, timeframe, "
                "notification_config, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'paused')",
                [user_id, strategy_name, strategy_id, indicator_id, symbol, exchange,
                 initial_capital, position_ratio, stop_loss_pct, timeframe,
                 notification_config],
            )
            sim_id = cur.lastrowid
            db.commit()
            cur.close()
        return sim_id

    @staticmethod
    def get(sim_strategy_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a simulated strategy by ID."""
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "SELECT id, user_id, strategy_name, strategy_id, indicator_id, symbol, "
                "exchange, initial_capital, position_ratio, stop_loss_pct, timeframe, "
                "notification_config, status, created_at, started_at, stopped_at "
                "FROM qd_sim_strategy WHERE id = ?",
                [sim_strategy_id],
            )
            row = cur.fetchone()
            cur.close()
        if not row:
            return None
        return {
            "id": row["id"], "user_id": row["user_id"],
            "strategy_name": row["strategy_name"],
            "strategy_id": row["strategy_id"], "indicator_id": row["indicator_id"],
            "symbol": row["symbol"], "exchange": row["exchange"],
            "initial_capital": row["initial_capital"],
            "position_ratio": row["position_ratio"],
            "stop_loss_pct": row["stop_loss_pct"],
            "timeframe": row["timeframe"],
            "notification_config": row["notification_config"],
            "status": row["status"],
            "created_at": str(row["created_at"]),
            "started_at": str(row.get("started_at", "")),
            "stopped_at": str(row.get("stopped_at", "")),
        }

    @staticmethod
    def list_for_user(user_id: int = 1, limit: int = 50) -> List[Dict[str, Any]]:
        """List simulated strategies for a user, ordered by most recent."""
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "SELECT id, strategy_name, symbol, exchange, status, "
                "initial_capital, timeframe, created_at "
                "FROM qd_sim_strategy WHERE user_id = ? "
                "ORDER BY id DESC LIMIT ?",
                [user_id, limit],
            )
            rows = cur.fetchall()
            cur.close()
        return [
            {"id": r["id"], "strategy_name": r["strategy_name"],
             "symbol": r["symbol"], "exchange": r["exchange"],
             "status": r["status"], "initial_capital": r["initial_capital"],
             "timeframe": r["timeframe"], "created_at": str(r["created_at"])}
            for r in rows
        ]

    @staticmethod
    def update_status(sim_strategy_id: int, status: str) -> bool:
        """Update strategy status (paused / running / stopped)."""
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "UPDATE qd_sim_strategy SET status = ?, updated_at = current_timestamp WHERE id = ?",
                [status, sim_strategy_id],
            )
            db.commit()
            cur.close()
        return True

    @staticmethod
    def delete(sim_strategy_id: int) -> None:
        """Delete a simulated strategy and all related records."""
        DuckDBManager.execute_insert(
            "DELETE FROM qd_signal_notification WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        DuckDBManager.execute_insert(
            "DELETE FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        DuckDBManager.execute_insert(
            "DELETE FROM qd_sim_trade WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        DuckDBManager.execute_insert(
            "DELETE FROM qd_sim_strategy WHERE id = ?",
            [sim_strategy_id],
        )
```

- [ ] **Step 2: Create Flask sim trading routes**

`backend_api_python/app/routes/sim_trading.py`:

```python
"""Simulated trading API — CRUD for sim strategies, start/stop, statistics."""
from flask import Blueprint, request, jsonify

from app.services.sim_strategy_service import SimStrategyService
from app.utils.auth import login_required
from app.utils.logger import get_logger

logger = get_logger(__name__)
sim_trading_bp = Blueprint('sim_trading', __name__)


@sim_trading_bp.route('/sim-strategies', methods=['GET'])
@login_required
def list_sim_strategies():
    """List simulated strategies for the current user."""
    user_id = request.args.get('user_id', 1, type=int)
    strategies = SimStrategyService.list_for_user(user_id=user_id)
    return jsonify({"code": 1, "data": strategies})


@sim_trading_bp.route('/sim-strategies', methods=['POST'])
@login_required
def create_sim_strategy():
    """Create a new simulated strategy."""
    data = request.get_json() or {}
    sim_id = SimStrategyService.create(
        user_id=data.get('user_id', 1),
        strategy_name=data.get('strategy_name', ''),
        strategy_id=data.get('strategy_id', 0),
        indicator_id=data.get('indicator_id', 0),
        symbol=data.get('symbol', ''),
        exchange=data.get('exchange', 'a_share'),
        initial_capital=data.get('initial_capital', 100000),
        position_ratio=data.get('position_ratio', 0.3),
        stop_loss_pct=data.get('stop_loss_pct', 0.05),
        timeframe=data.get('timeframe', '1d'),
        notification_config=json.dumps(data.get('notification_config', {})) if isinstance(data.get('notification_config'), dict) else data.get('notification_config', ''),
    )
    return jsonify({"code": 1, "data": {"id": sim_id}})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>', methods=['GET'])
@login_required
def get_sim_strategy(sim_id):
    """Get simulated strategy detail."""
    strategy = SimStrategyService.get(sim_id)
    if not strategy:
        return jsonify({"code": 0, "msg": "Sim strategy not found"}), 404
    return jsonify({"code": 1, "data": strategy})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>', methods=['DELETE'])
@login_required
def delete_sim_strategy(sim_id):
    """Delete a simulated strategy and all its data."""
    SimStrategyService.delete(sim_id)
    return jsonify({"code": 1, "msg": "Deleted"})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/start', methods=['POST'])
@login_required
def start_sim_strategy(sim_id):
    """Start a simulated strategy (set status to running)."""
    from app import get_sim_strategy_executor
    executor = get_sim_strategy_executor()
    success = executor.start_strategy(sim_id)
    if success:
        return jsonify({"code": 1, "msg": "Sim strategy started"})
    return jsonify({"code": 0, "msg": "Failed to start (already running or max threads reached)"})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/stop', methods=['POST'])
@login_required
def stop_sim_strategy(sim_id):
    """Stop a simulated strategy."""
    from app import get_sim_strategy_executor
    executor = get_sim_strategy_executor()
    executor.stop_strategy(sim_id)
    SimStrategyService.update_status(sim_id, 'stopped')
    return jsonify({"code": 1, "msg": "Sim strategy stopped"})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/trades', methods=['GET'])
@login_required
def list_sim_trades(sim_id):
    """List simulated trades for a strategy."""
    from app.utils.db_duckdb import DuckDBManager
    limit = request.args.get('limit', 100, type=int)
    rows = DuckDBManager.execute(
        "SELECT id, sim_strategy_id, symbol, trade_type, price, amount, "
        "signal_type, signal_time, executed_at, commission, slippage_pct, note "
        "FROM qd_sim_trade WHERE sim_strategy_id = ? ORDER BY id DESC LIMIT ?",
        [sim_id, limit],
    )
    trades = [
        {"id": r[0], "sim_strategy_id": r[1], "symbol": r[2], "trade_type": r[3],
         "price": r[4], "amount": r[5], "signal_type": r[6],
         "signal_time": str(r[7]), "executed_at": str(r[8]),
         "commission": r[9], "slippage_pct": r[10], "note": r[11]}
        for r in rows
    ]
    return jsonify({"code": 1, "data": trades})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/snapshots', methods=['GET'])
@login_required
def list_snapshots(sim_id):
    """List daily position snapshots for a strategy."""
    from app.utils.db_duckdb import DuckDBManager
    rows = DuckDBManager.execute(
        "SELECT id, date, total_value, cash, daily_return_pct, "
        "cumulative_return_pct, max_drawdown_pct, unrealized_pnl "
        "FROM qd_sim_position_snapshot WHERE sim_strategy_id = ? "
        "ORDER BY date ASC",
        [sim_id],
    )
    snapshots = [
        {"id": r[0], "date": str(r[1]), "total_value": r[2], "cash": r[3],
         "daily_return_pct": r[4], "cumulative_return_pct": r[5],
         "max_drawdown_pct": r[6], "unrealized_pnl": r[7]}
        for r in rows
    ]
    return jsonify({"code": 1, "data": snapshots})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/stats', methods=['GET'])
@login_required
def get_sim_stats(sim_id):
    """Get aggregate statistics for a simulated strategy."""
    from app.utils.db_duckdb import DuckDBManager
    # Cumulative return, max drawdown, Sharpe ratio
    row = DuckDBManager.execute_one(
        "SELECT MAX(cumulative_return_pct) as cum_ret, "
        "MIN(max_drawdown_pct) as max_dd, "
        "AVG(daily_return_pct) / NULLIF(STDDEV(daily_return_pct), 0) * SQRT(252) as sharpe "
        "FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
        [sim_id],
    )
    if not row:
        return jsonify({"code": 1, "data": {"cumulative_return_pct": 0, "max_drawdown_pct": 0, "sharpe_ratio": 0}})
    return jsonify({"code": 1, "data": {
        "cumulative_return_pct": row[0] or 0,
        "max_drawdown_pct": row[1] or 0,
        "sharpe_ratio": row[2] or 0,
    }})


import json
```

- [ ] **Step 3: Register sim_trading_bp in routes/__init__.py**

Add after the agent_bp registration:

```python
from app.routes.sim_trading import sim_trading_bp
app.register_blueprint(sim_trading_bp, url_prefix='/api/sim-trading')
```

- [ ] **Step 4: Run tests**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

Expected: 325+ passed

- [ ] **Step 5: Commit**

```bash
git add backend_api_python/ && git commit -m "feat: add SimStrategyService CRUD + Flask sim trading routes"
```

---

## Task 3: SimTradeExecutor — Simulated Order Execution + Commission/Slippage

**Files:**
- Create: `backend_api_python/app/services/sim_trade_executor.py`

- [ ] **Step 1: Create SimTradeExecutor**

`backend_api_python/app/services/sim_trade_executor.py`:

```python
"""Simulated trade execution: order placement, commission/slippage calculation."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

from app.utils.db_duckdb import DuckDBManager

logger = logging.getLogger(__name__)


class SimTradeExecutor:
    """Executes simulated trades: calculates price, commission, slippage, records to DuckDB."""

    # Commission/slippage defaults (overridable via qd_config)
    _DEFAULTS = {
        "a_share": {
            "commission_buy_pct": 0.0003,
            "commission_sell_pct": 0.0003,
            "stamp_duty_pct": 0.001,  # only on sell
            "slippage_pct": 0.0005,
            "lot_size": 100,
        },
        "hk": {
            "commission_pct": 0.002,
            "stamp_duty_pct": 0.001,
            "slippage_pct": 0.001,
            "lot_size": 1,
        },
        "us": {
            "commission_per_share": 0.005,
            "commission_min": 1.0,
            "slippage_pct": 0.0005,
            "lot_size": 1,
        },
    }

    @staticmethod
    def get_exchange_params(exchange: str) -> Dict[str, Any]:
        """Load commission/slippage params from qd_config, falling back to defaults."""
        params = dict(SimTradeExecutor._DEFAULTS.get(exchange, SimTradeExecutor._DEFAULTS["a_share"]))
        # Override from qd_config if present
        config_keys = {
            "a_share": [
                ("sim_commission_a_share_buy", "commission_buy_pct", float),
                ("sim_commission_a_share_sell", "commission_sell_pct", float),
                ("sim_stamp_duty_a_share", "stamp_duty_pct", float),
                ("sim_slippage_a_share", "slippage_pct", float),
            ],
            "hk": [
                ("sim_commission_hk", "commission_pct", float),
                ("sim_stamp_duty_hk", "stamp_duty_pct", float),
                ("sim_slippage_hk", "slippage_pct", float),
            ],
            "us": [
                ("sim_commission_us_per_share", "commission_per_share", float),
                ("sim_commission_us_min", "commission_min", float),
                ("sim_slippage_us", "slippage_pct", float),
            ],
        }
        for config_key, param_name, cast in config_keys.get(exchange, []):
            row = DuckDBManager.execute_one("SELECT value FROM qd_config WHERE key = ?", [config_key])
            if row and row[0]:
                try:
                    params[param_name] = cast(row[0])
                except (ValueError, TypeError):
                    pass
        return params

    @staticmethod
    def calculate_commission(
        exchange: str, trade_type: str, price: float, amount: int
    ) -> float:
        """Calculate simulated commission for a trade."""
        params = SimTradeExecutor.get_exchange_params(exchange)
        trade_value = price * amount

        if exchange == "a_share":
            commission_pct = params.get(
                "commission_buy_pct" if trade_type == "buy" else "commission_sell_pct",
                0.0003,
            )
            commission = trade_value * commission_pct
            # Stamp duty on sell only
            if trade_type == "sell":
                commission += trade_value * params.get("stamp_duty_pct", 0.001)
            return round(commission, 2)

        elif exchange == "hk":
            commission = trade_value * params.get("commission_pct", 0.002)
            if trade_type == "sell":
                commission += trade_value * params.get("stamp_duty_pct", 0.001)
            return round(commission, 2)

        elif exchange == "us":
            per_share = params.get("commission_per_share", 0.005)
            min_commission = params.get("commission_min", 1.0)
            commission = max(amount * per_share, min_commission)
            return round(commission, 2)

        return round(trade_value * 0.001, 2)

    @staticmethod
    def calculate_simulated_price(
        price: float, trade_type: str, slippage_pct: float
    ) -> float:
        """Apply slippage to the execution price."""
        direction = 1 if trade_type == "buy" else -1
        return round(price * (1 + slippage_pct * direction), 4)

    @staticmethod
    def execute_trade(
        sim_strategy_id: int,
        symbol: str,
        exchange: str,
        trade_type: str,
        price: float,
        amount: int,
        signal_type: str = "",
        signal_time: str = "",
        note: str = "",
    ) -> int:
        """Execute a simulated trade: calculate costs, write to DuckDB. Returns trade ID."""
        params = SimTradeExecutor.get_exchange_params(exchange)
        slippage_pct = params.get("slippage_pct", 0.0005)
        simulated_price = SimTradeExecutor.calculate_simulated_price(price, trade_type, slippage_pct)
        commission = SimTradeExecutor.calculate_commission(exchange, trade_type, simulated_price, amount)

        DuckDBManager.execute_insert(
            "INSERT INTO qd_sim_trade "
            "(sim_strategy_id, symbol, trade_type, price, amount, signal_type, "
            "signal_time, commission, slippage_pct, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [sim_strategy_id, symbol, trade_type, simulated_price, amount,
             signal_type, signal_time, commission, slippage_pct, note],
        )
        row = DuckDBManager.execute_one(
            "SELECT id FROM qd_sim_trade WHERE sim_strategy_id = ? ORDER BY id DESC LIMIT 1",
            [sim_strategy_id],
        )
        return row[0] if row else 0
```

- [ ] **Step 2: Run tests**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

Expected: 325+ passed

- [ ] **Step 3: Commit**

```bash
git add backend_api_python/ && git commit -m "feat: add SimTradeExecutor with commission/slippage calculation"
```

---

## Task 4: NotificationService — WeChat/Feishu/DingDing Webhooks

**Files:**
- Create: `backend_api_python/app/services/notification_service.py`

- [ ] **Step 1: Create NotificationService**

`backend_api_python/app/services/notification_service.py`:

```python
"""Push notification service — WeChat Work, Feishu, DingDing webhooks."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict

import httpx

from app.utils.db_duckdb import DuckDBManager

logger = logging.getLogger(__name__)


class NotificationService:
    """Send signal notifications via webhook channels."""

    @staticmethod
    def send(
        sim_strategy_id: int,
        signal_type: str,
        signal_time: str,
        content: str,
        channel_config: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Send notification to configured channel and log to DuckDB.

        Args:
            sim_strategy_id: Simulated strategy ID.
            signal_type: Signal type (buy_signal / sell_signal).
            signal_time: Signal trigger timestamp.
            content: Markdown notification content.
            channel_config: Dict with 'type' (wechat/feishu/dingding) and connection params.

        Returns:
            Dict with 'status' (sent/failed) and 'response'.
        """
        channel = channel_config.get("type", "")
        result = {"status": "failed", "response": ""}

        try:
            if channel == "wechat":
                result = NotificationService._send_wechat(channel_config, content)
            elif channel == "feishu":
                result = NotificationService._send_feishu(channel_config, content)
            elif channel == "dingding":
                result = NotificationService._send_dingding(channel_config, content)
            else:
                result = {"status": "failed", "response": f"Unknown channel: {channel}"}
        except Exception as exc:
            logger.warning("Notification send failed: %s", exc)
            result = {"status": "failed", "response": str(exc)[:200]}

        # Log to DuckDB
        DuckDBManager.execute_insert(
            "INSERT INTO qd_signal_notification "
            "(sim_strategy_id, signal_type, signal_time, notification_channel, "
            "notification_content, notification_status, webhook_response) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [sim_strategy_id, signal_type, signal_time, channel,
             content, result["status"], result.get("response", "")],
        )
        return result

    @staticmethod
    def _send_wechat(config: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Send via WeChat Work webhook."""
        url = config.get("webhook_url", "")
        key = config.get("key", "")
        if not url:
            return {"status": "failed", "response": "Missing webhook_url"}
        full_url = f"{url}?key={key}" if key else url
        payload = {"msgtype": "markdown", "markdown": {"content": content}}
        resp = httpx.post(full_url, json=payload, timeout=10)
        return {"status": "sent" if resp.status_code == 200 else "failed", "response": resp.text[:500]}

    @staticmethod
    def _send_feishu(config: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Send via Feishu webhook."""
        webhook_url = config.get("webhook_url", "")
        if not webhook_url:
            return {"status": "failed", "response": "Missing webhook_url"}
        payload = {"msg_type": "interactive",
                   "card": {"elements": [{"tag": "markdown", "content": content}]}}
        headers = {}
        # If app_id/app_secret provided, get tenant_access_token first
        app_id = config.get("app_id", "")
        app_secret = config.get("app_secret", "")
        if app_id and app_secret:
            try:
                token_resp = httpx.post(
                    "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
                    json={"app_id": app_id, "app_secret": app_secret}, timeout=10,
                )
                token = token_resp.json().get("tenant_access_token", "")
                headers["Authorization"] = f"Bearer {token}"
            except Exception:
                pass
        resp = httpx.post(webhook_url, headers=headers, json=payload, timeout=10)
        return {"status": "sent" if resp.status_code == 200 else "failed", "response": resp.text[:500]}

    @staticmethod
    def _send_dingding(config: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Send via DingDing webhook."""
        webhook_url = config.get("webhook_url", "")
        token = config.get("token", "")
        if not webhook_url:
            return {"status": "failed", "response": "Missing webhook_url"}
        full_url = f"{webhook_url}?access_token={token}" if token else webhook_url
        payload = {"msgtype": "markdown",
                   "markdown": {"title": "Axi Quant Signal", "text": content}}
        resp = httpx.post(full_url, json=payload, timeout=10)
        return {"status": "sent" if resp.status_code == 200 else "failed", "response": resp.text[:500]}

    @staticmethod
    def format_signal_content(
        strategy_name: str, symbol: str, signal_type: str,
        price: float, amount: int, total_value: float,
    ) -> str:
        """Format notification content in Markdown."""
        direction = "买入" if signal_type == "buy_signal" else "卖出"
        return (
            f"**Axi Quant 信号通知**\n\n"
            f"策略：{strategy_name}\n\n"
            f"标的：{symbol}\n\n"
            f"信号：{direction}\n\n"
            f"模拟价格：{price:,.2f}\n\n"
            f"模拟数量：{amount}\n\n"
            f"当前模拟净值：{total_value:,.2f}"
        )
```

- [ ] **Step 2: Run tests**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

- [ ] **Step 3: Commit**

```bash
git add backend_api_python/ && git commit -m "feat: add NotificationService (WeChat/Feishu/DingDing webhooks)"
```

---

## Task 5: SimStrategyExecutor — Daemon Thread Loop

**Files:**
- Create: `backend_api_python/app/services/sim_strategy_executor.py`
- Modify: `backend_api_python/app/__init__.py` — add get_sim_strategy_executor() singleton

- [ ] **Step 1: Create SimStrategyExecutor**

`backend_api_python/app/services/sim_strategy_executor.py`:

```python
"""SimStrategyExecutor: daemon thread per sim strategy, polls market data, checks conditions, executes trades."""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.utils.db_duckdb import DuckDBManager
from app.utils.logger import get_logger
from app.data_sources import DataSourceFactory

logger = get_logger(__name__)


class SimStrategyExecutor:
    """Manages daemon threads for running simulated strategies."""

    def __init__(self):
        self.running_strategies: Dict[int, threading.Thread] = {}
        self.lock = threading.Lock()
        self.max_threads = int(os.getenv("SIM_STRATEGY_MAX_THREADS", "32"))
        self._last_start_failure: str = ""

    def start_strategy(self, sim_strategy_id: int) -> bool:
        """Start a daemon thread for a simulated strategy."""
        with self.lock:
            if sim_strategy_id in self.running_strategies:
                self._last_start_failure = f"Strategy {sim_strategy_id} already running"
                return False
            if len(self.running_strategies) >= self.max_threads:
                self._last_start_failure = f"Max threads reached ({self.max_threads})"
                return False

            # Update status in DuckDB
            DuckDBManager.execute_insert(
                "UPDATE qd_sim_strategy SET status = 'running', started_at = current_timestamp WHERE id = ?",
                [sim_strategy_id],
            )

            thread = threading.Thread(
                target=self._run_strategy_loop,
                args=(sim_strategy_id,),
                daemon=True,
                name=f"sim-strategy-{sim_strategy_id}",
            )
            self.running_strategies[sim_strategy_id] = thread
            thread.start()
            logger.info("SimStrategyExecutor: started strategy %d", sim_strategy_id)
            return True

    def stop_strategy(self, sim_strategy_id: int) -> None:
        """Stop a running strategy thread."""
        with self.lock:
            if sim_strategy_id not in self.running_strategies:
                return
            # Set status to paused so the thread loop exits
            DuckDBManager.execute_insert(
                "UPDATE qd_sim_strategy SET status = 'paused' WHERE id = ?",
                [sim_strategy_id],
            )
            # Thread will exit on next iteration check
            del self.running_strategies[sim_strategy_id]
        logger.info("SimStrategyExecutor: stopped strategy %d", sim_strategy_id)

    def _run_strategy_loop(self, sim_strategy_id: int) -> None:
        """Main loop for a single simulated strategy."""
        strategy = self._load_strategy(sim_strategy_id)
        if not strategy:
            logger.error("SimStrategy %d not found, exiting thread", sim_strategy_id)
            return

        logger.info("SimStrategy %d loop started: symbol=%s exchange=%s",
                     sim_strategy_id, strategy["symbol"], strategy["exchange"])

        # Initialize simulated portfolio
        cash = strategy["initial_capital"]
        positions: Dict[str, int] = {}  # symbol -> amount
        total_value = cash

        # Track last processed date for daily snapshot
        last_snapshot_date: Optional[str] = None

        while True:
            # Check if strategy is still running
            status_row = DuckDBManager.execute_one(
                "SELECT status FROM qd_sim_strategy WHERE id = ?", [sim_strategy_id]
            )
            if not status_row or status_row[0] != "running":
                logger.info("SimStrategy %d no longer running, exiting loop", sim_strategy_id)
                break

            try:
                # Check if we're in trading hours
                if not self._is_trading_hours(strategy["exchange"]):
                    time.sleep(60)
                    continue

                # Fetch current market data
                current_price = self._fetch_current_price(strategy)
                if current_price is None or current_price <= 0:
                    logger.warning("SimStrategy %d: no price data for %s, skipping",
                                  sim_strategy_id, strategy["symbol"])
                    time.sleep(self._get_interval(strategy["timeframe"]))
                    continue

                # Check buy/sell conditions using indicator
                signals = self._check_conditions(strategy, current_price)

                for signal in signals:
                    from app.services.sim_trade_executor import SimTradeExecutor

                    trade_type = signal["trade_type"]
                    exchange = strategy["exchange"]
                    lot_size = SimTradeExecutor.get_exchange_params(exchange).get("lot_size", 100)

                    if trade_type == "buy" and cash > 0:
                        # Calculate buy amount
                        params = SimTradeExecutor.get_exchange_params(exchange)
                        slippage_pct = params.get("slippage_pct", 0.0005)
                        sim_price = SimTradeExecutor.calculate_simulated_price(
                            current_price, "buy", slippage_pct
                        )
                        max_shares = int(cash * strategy["position_ratio"] / sim_price / lot_size) * lot_size
                        amount = max(max_shares, lot_size)
                        if amount * sim_price > cash:
                            amount = lot_size  # minimum lot

                        trade_id = SimTradeExecutor.execute_trade(
                            sim_strategy_id=sim_strategy_id,
                            symbol=strategy["symbol"],
                            exchange=exchange,
                            trade_type="buy",
                            price=current_price,
                            amount=amount,
                            signal_type=signal["signal_type"],
                            signal_time=datetime.now(timezone.utc).isoformat(),
                        )
                        # Update portfolio
                        commission = SimTradeExecutor.calculate_commission(exchange, "buy", sim_price, amount)
                        cash -= (sim_price * amount + commission)
                        positions[strategy["symbol"]] = positions.get(strategy["symbol"], 0) + amount

                    elif trade_type == "sell" and positions.get(strategy["symbol"], 0) > 0:
                        amount = positions[strategy["symbol"]]
                        trade_id = SimTradeExecutor.execute_trade(
                            sim_strategy_id=sim_strategy_id,
                            symbol=strategy["symbol"],
                            exchange=exchange,
                            trade_type="sell",
                            price=current_price,
                            amount=amount,
                            signal_type=signal["signal_type"],
                            signal_time=datetime.now(timezone.utc).isoformat(),
                        )
                        # Update portfolio
                        params = SimTradeExecutor.get_exchange_params(exchange)
                        slippage_pct = params.get("slippage_pct", 0.0005)
                        sim_price = SimTradeExecutor.calculate_simulated_price(current_price, "sell", slippage_pct)
                        commission = SimTradeExecutor.calculate_commission(exchange, "sell", sim_price, amount)
                        cash += (sim_price * amount - commission)
                        positions[strategy["symbol"]] = 0

                    # Send notification if configured
                    if strategy.get("notification_config"):
                        self._send_notification(strategy, signal, current_price, positions.get(strategy["symbol"], 0), cash + positions.get(strategy["symbol"], 0) * current_price)

                # Check if we should take a daily snapshot
                today = datetime.now().strftime("%Y-%m-%d")
                if self._is_market_close(strategy["exchange"]) and last_snapshot_date != today:
                    total_value = cash + sum(
                        positions.get(s, 0) * current_price for s in positions
                    )
                    self._take_daily_snapshot(
                        sim_strategy_id, today, total_value, cash, positions, strategy["initial_capital"]
                    )
                    last_snapshot_date = today

            except Exception as exc:
                logger.error("SimStrategy %d loop error: %s", sim_strategy_id, exc)

            time.sleep(self._get_interval(strategy["timeframe"]))

    def _load_strategy(self, sim_strategy_id: int) -> Optional[Dict[str, Any]]:
        """Load strategy config from DuckDB."""
        row = DuckDBManager.execute_one(
            "SELECT id, user_id, strategy_name, strategy_id, indicator_id, symbol, "
            "exchange, initial_capital, position_ratio, stop_loss_pct, timeframe, "
            "notification_config, status "
            "FROM qd_sim_strategy WHERE id = ?",
            [sim_strategy_id],
        )
        if not row:
            return None
        return {
            "id": row[0], "user_id": row[1], "strategy_name": row[2],
            "strategy_id": row[3], "indicator_id": row[4], "symbol": row[5],
            "exchange": row[6], "initial_capital": row[7],
            "position_ratio": row[8], "stop_loss_pct": row[9],
            "timeframe": row[10],
            "notification_config": row[11] if row[11] else "",
            "status": row[12],
        }

    def _fetch_current_price(self, strategy: Dict) -> Optional[float]:
        """Fetch current price from data source."""
        try:
            market = self._exchange_to_market(strategy["exchange"])
            source = DataSourceFactory.get_source(market)
            ticker = source.get_ticker(strategy["symbol"])
            if ticker and "price" in ticker:
                return float(ticker["price"])
        except Exception as exc:
            logger.warning("Price fetch failed for %s: %s", strategy["symbol"], exc)
        return None

    def _exchange_to_market(self, exchange: str) -> str:
        """Map exchange name to DataSourceFactory market category."""
        mapping = {"a_share": "CNStock", "hk": "HKStock", "us": "USStock"}
        return mapping.get(exchange, "USStock")

    def _check_conditions(self, strategy: Dict, current_price: float) -> list:
        """Check indicator conditions and return signal list.

        This is a simplified placeholder that reads indicator_config and
        delegates to the strategy script runtime for real condition checking.
        For now, returns an empty list (no signals) until the full indicator
        condition engine is integrated in Phase 4.
        """
        # TODO: integrate with strategy_script_runtime for real condition checking
        return []

    def _is_trading_hours(self, exchange: str) -> bool:
        """Check if current time is within trading hours for the exchange."""
        now = datetime.now()
        hour = now.hour
        if exchange == "a_share":
            # A-stock: 9:30-11:30, 13:00-15:00 (CST)
            return (9 <= hour <= 11) or (13 <= hour <= 15)
        elif exchange == "hk":
            # HK stock: 9:30-16:00 (HKT = CST)
            return 9 <= hour <= 16
        elif exchange == "us":
            # US stock: 9:30-16:00 ET = 21:30-4:00 CST (next day)
            return hour >= 21 or hour <= 4
        return True

    def _is_market_close(self, exchange: str) -> bool:
        """Check if the market has just closed (for snapshot timing)."""
        now = datetime.now()
        hour = now.hour
        minute = now.minute
        if exchange == "a_share":
            return hour == 15 and minute >= 0
        elif exchange == "hk":
            return hour == 16 and minute >= 0
        elif exchange == "us":
            return hour == 4 and minute >= 0
        return False

    def _get_interval(self, timeframe: str) -> float:
        """Map timeframe to polling interval in seconds."""
        mapping = {"1min": 60, "5min": 300, "15min": 900, "1h": 3600, "1d": 3600}
        return mapping.get(timeframe, 60)

    def _send_notification(self, strategy, signal, price, position_amount, total_value):
        """Send push notification for a signal."""
        try:
            from app.services.notification_service import NotificationService
            config = json.loads(strategy.get("notification_config", "{}"))
            if not config or not config.get("enabled", True):
                return
            channels = config.get("channels", [])
            signal_type = "buy_signal" if signal["trade_type"] == "buy" else "sell_signal"
            content = NotificationService.format_signal_content(
                strategy["strategy_name"], strategy["symbol"],
                signal_type, price, position_amount, total_value
            )
            for channel_conf in channels:
                NotificationService.send(
                    sim_strategy_id=strategy["id"],
                    signal_type=signal_type,
                    signal_time=datetime.now(timezone.utc).isoformat(),
                    content=content,
                    channel_config=channel_conf,
                )
        except Exception as exc:
            logger.warning("Notification send error: %s", exc)

    def _take_daily_snapshot(
        self, sim_strategy_id: int, date: str, total_value: float,
        cash: float, positions: Dict[str, int], initial_capital: float,
    ) -> None:
        """Compute and record a daily position snapshot."""
        cumulative_return_pct = (total_value - initial_capital) / initial_capital * 100
        # Query max drawdown from existing snapshots
        dd_row = DuckDBManager.execute_one(
            "SELECT MIN(max_drawdown_pct) FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        max_dd_so_far = dd_row[0] if dd_row and dd_row[0] else 0
        # Current drawdown from peak
        peak_row = DuckDBManager.execute_one(
            "SELECT MAX(total_value) FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        peak = peak_row[0] if peak_row and peak_row[0] else initial_capital
        current_dd = (peak - total_value) / peak * 100 if peak > 0 else 0
        max_drawdown_pct = min(max_dd_so_far, current_dd)

        positions_json = json.dumps(
            [{"symbol": s, "amount": a} for s, a in positions.items() if a > 0]
        )

        # Previous day's total for daily return
        prev_row = DuckDBManager.execute_one(
            "SELECT total_value FROM qd_sim_position_snapshot "
            "WHERE sim_strategy_id = ? ORDER BY date DESC LIMIT 1",
            [sim_strategy_id],
        )
        prev_total = prev_row[0] if prev_row and prev_row[0] else initial_capital
        daily_return_pct = (total_value - prev_total) / prev_total * 100 if prev_total > 0 else 0

        unrealized_pnl = total_value - initial_capital

        DuckDBManager.execute_insert(
            "INSERT INTO qd_sim_position_snapshot "
            "(sim_strategy_id, date, total_value, cash, positions_json, "
            "daily_return_pct, cumulative_return_pct, max_drawdown_pct, unrealized_pnl) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [sim_strategy_id, date, total_value, cash, positions_json,
             daily_return_pct, cumulative_return_pct, max_drawdown_pct, unrealized_pnl],
        )
        logger.info("SimStrategy %d: daily snapshot recorded for %s, value=%.2f, cum_ret=%.2f%%",
                    sim_strategy_id, date, total_value, cumulative_return_pct)
```

- [ ] **Step 2: Add get_sim_strategy_executor() to app/__init__.py**

Add near the existing `get_trading_executor()`:

```python
_sim_strategy_executor = None

def get_sim_strategy_executor():
    """Get the SimStrategyExecutor singleton."""
    global _sim_strategy_executor
    if _sim_strategy_executor is None:
        from app.services.sim_strategy_executor import SimStrategyExecutor
        _sim_strategy_executor = SimStrategyExecutor()
    return _sim_strategy_executor
```

- [ ] **Step 3: Run tests**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

- [ ] **Step 4: Commit**

```bash
git add backend_api_python/ && git commit -m "feat: add SimStrategyExecutor daemon thread + daily snapshot"
```

---

## Task 6: Sim Trading Test Suite

**Files:**
- Create: `backend_api_python/tests/test_sim_trading.py`

- [ ] **Step 1: Create test_sim_trading.py**

Test SimStrategyService CRUD, SimTradeExecutor commission/slippage, NotificationService, and route registration:

```python
"""Tests for simulated trading: service CRUD, executor, notification, routes."""
import json
import pytest
from unittest.mock import MagicMock, patch
from app import create_app


@pytest.fixture
def app():
    """Create Flask app with DuckDB for testing."""
    app = create_app()
    with app.app_context():
        yield app


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


# ── SimStrategyService ──

class TestSimStrategyCreate:
    def test_create_returns_id(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        sim_id = SimStrategyService.create(
            strategy_name="MACD Test", symbol="600519", exchange="a_share"
        )
        assert sim_id > 0

    def test_create_with_defaults(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        sim_id = SimStrategyService.create(strategy_name="Test", symbol="AAPL", exchange="us")
        strategy = SimStrategyService.get(sim_id)
        assert strategy["initial_capital"] == 100000
        assert strategy["position_ratio"] == 0.3
        assert strategy["status"] == "paused"


class TestSimStrategyGet:
    def test_get_existing(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        sim_id = SimStrategyService.create(strategy_name="Test", symbol="600519")
        result = SimStrategyService.get(sim_id)
        assert result["symbol"] == "600519"

    def test_get_not_found(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        result = SimStrategyService.get(999999)
        assert result is None


class TestSimStrategyList:
    def test_list_for_user(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        SimStrategyService.create(strategy_name="Test1", symbol="600519", user_id=1)
        SimStrategyService.create(strategy_name="Test2", symbol="AAPL", exchange="us", user_id=1)
        strategies = SimStrategyService.list_for_user(user_id=1)
        assert len(strategies) >= 2


class TestSimStrategyUpdate:
    def test_update_status(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        sim_id = SimStrategyService.create(strategy_name="Test", symbol="600519")
        SimStrategyService.update_status(sim_id, "running")
        strategy = SimStrategyService.get(sim_id)
        assert strategy["status"] == "running"


class TestSimStrategyDelete:
    def test_delete_removes_strategy(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        sim_id = SimStrategyService.create(strategy_name="Test", symbol="600519")
        SimStrategyService.delete(sim_id)
        result = SimStrategyService.get(sim_id)
        assert result is None


# ── SimTradeExecutor ──

class TestCommissionCalculation:
    def test_a_share_buy_commission(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        commission = SimTradeExecutor.calculate_commission("a_share", "buy", 100.0, 100)
        assert commission > 0
        # 万3 * 100 * 100 = 3.0
        assert abs(commission - 3.0) < 0.1

    def test_a_share_sell_with_stamp_duty(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        commission = SimTradeExecutor.calculate_commission("a_share", "sell", 100.0, 100)
        # 万3 + 千1 stamp duty = 3.0 + 10.0 = 13.0
        assert commission > 10

    def test_hk_commission(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        commission = SimTradeExecutor.calculate_commission("hk", "buy", 100.0, 100)
        # 千2 * 10000 = 20.0
        assert commission > 0

    def test_us_commission(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        commission = SimTradeExecutor.calculate_commission("us", "buy", 100.0, 100)
        # 0.005 * 100 = 0.5, min=1 → 1.0
        assert commission >= 1.0


class TestSlippage:
    def test_buy_slippage_increases_price(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        price = SimTradeExecutor.calculate_simulated_price(100.0, "buy", 0.0005)
        assert price > 100.0

    def test_sell_slippage_decreases_price(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        price = SimTradeExecutor.calculate_simulated_price(100.0, "sell", 0.0005)
        assert price < 100.0


class TestSimTradeExecution:
    def test_execute_trade_records_to_db(self, app):
        from app.services.sim_trade_executor import SimTradeExecutor
        from app.services.sim_strategy_service import SimStrategyService
        sim_id = SimStrategyService.create(strategy_name="Test", symbol="600519")
        trade_id = SimTradeExecutor.execute_trade(
            sim_strategy_id=sim_id, symbol="600519", exchange="a_share",
            trade_type="buy", price=100.0, amount=100, signal_type="MACD金叉"
        )
        assert trade_id > 0


# ── NotificationService ──

class TestNotificationFormat:
    def test_format_buy_signal(self):
        from app.services.notification_service import NotificationService
        content = NotificationService.format_signal_content(
            "MACD策略", "600519", "buy_signal", 1856.0, 300, 103200.0
        )
        assert "买入" in content
        assert "600519" in content

    def test_format_sell_signal(self):
        from app.services.notification_service import NotificationService
        content = NotificationService.format_signal_content(
            "MACD策略", "600519", "sell_signal", 1900.0, 300, 108000.0
        )
        assert "卖出" in content


class TestNotificationSend:
    @patch("app.services.notification_service.httpx.post")
    def test_wechat_send_success(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200, text="ok")
        from app.services.notification_service import NotificationService
        from app.services.sim_strategy_service import SimStrategyService
        sim_id = SimStrategyService.create(strategy_name="Test", symbol="600519")
        result = NotificationService.send(
            sim_strategy_id=sim_id, signal_type="buy_signal",
            signal_time="2026-01-01", content="test",
            channel_config={"type": "wechat", "webhook_url": "https://example.com", "key": "abc"},
        )
        assert result["status"] == "sent"

    def test_missing_webhook_url(self):
        from app.services.notification_service import NotificationService
        result = NotificationService._send_wechat({}, "test")
        assert result["status"] == "failed"


# ── SimStrategyExecutor ──

class TestSimStrategyExecutor:
    def test_executor_init(self):
        from app.services.sim_strategy_executor import SimStrategyExecutor
        executor = SimStrategyExecutor()
        assert executor.max_threads > 0
        assert len(executor.running_strategies) == 0

    def test_exchange_to_market_mapping(self):
        from app.services.sim_strategy_executor import SimStrategyExecutor
        executor = SimStrategyExecutor()
        assert executor._exchange_to_market("a_share") == "CNStock"
        assert executor._exchange_to_market("hk") == "HKStock"
        assert executor._exchange_to_market("us") == "USStock"

    def test_get_interval(self):
        from app.services.sim_strategy_executor import SimStrategyExecutor
        executor = SimStrategyExecutor()
        assert executor._get_interval("1min") == 60
        assert executor._get_interval("5min") == 300
        assert executor._get_interval("1d") == 3600


# ── Flask Routes ──

class TestSimTradingRoutes:
    def test_sim_strategy_routes_registered(self, app):
        rules = [r.rule for r in app.url_map.iter_rules()]
        assert any("/api/sim-trading" in r for r in rules)

    def test_list_sim_strategies(self, client):
        resp = client.get("/api/sim-trading/sim-strategies")
        assert resp.status_code == 200

    def test_create_sim_strategy(self, client):
        resp = client.post("/api/sim-trading/sim-strategies", json={
            "strategy_name": "MACD Test", "symbol": "600519", "exchange": "a_share",
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["code"] == 1
```

- [ ] **Step 2: Run all tests**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

Expected: 350+ passed

- [ ] **Step 3: Commit**

```bash
git add backend_api_python/ && git commit -m "test: add sim trading test suite (CRUD, commission, notification, routes)"
```

---

## Task 7: Agent Integration + App Startup Hooks

**Files:**
- Modify: `backend_api_python/app/services/agent/tools/strategy_tool.py` — add sim strategy actions
- Modify: `backend_api_python/app/__init__.py` — add sim strategy executor startup

- [ ] **Step 1: Add sim strategy actions to strategy_tool.py**

Add two new actions: `sim_create` and `sim_stats` to the StrategyTool. Update the `action` enum and add handlers:

In `parameters["properties"]["action"]["enum"]`, add `"sim_create"` and `"sim_stats"`.

In the `execute()` method, add:

```python
if action == "sim_create":
    return self._create_sim_strategy(kwargs, user_id)
if action == "sim_stats":
    return self._sim_strategy_stats(kwargs, user_id)
```

Add two new methods:

```python
def _create_sim_strategy(self, kwargs: dict, user_id: int) -> str:
    """Create a simulated trading strategy."""
    from app.services.sim_strategy_service import SimStrategyService

    strategy_name = kwargs.get("strategy_name", "")
    symbol = kwargs.get("symbol", "")
    exchange = kwargs.get("exchange", "a_share")
    timeframe = kwargs.get("timeframe", "1d")
    initial_capital = float(kwargs.get("initial_capital", 100000) or 100000)
    position_ratio = float(kwargs.get("position_ratio", 0.3) or 0.3)
    stop_loss_pct = float(kwargs.get("stop_loss_pct", 0.05) or 0.05)
    indicator_id = int(kwargs.get("indicator_id", 0) or 0)

    if not strategy_name or not symbol:
        return json.dumps({"status": "error", "error": "strategy_name and symbol required"}, ensure_ascii=False)

    try:
        sim_id = SimStrategyService.create(
            user_id=user_id, strategy_name=strategy_name,
            strategy_id=0, indicator_id=indicator_id,
            symbol=symbol, exchange=exchange,
            initial_capital=initial_capital, position_ratio=position_ratio,
            stop_loss_pct=stop_loss_pct, timeframe=timeframe,
        )
        return json.dumps({"status": "ok", "sim_strategy_id": sim_id, "strategy_name": strategy_name}, ensure_ascii=False)
    except Exception as exc:
        return json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False)

def _sim_strategy_stats(self, kwargs: dict, user_id: int) -> str:
    """Get statistics for a simulated strategy."""
    from app.utils.db_duckdb import DuckDBManager
    sim_id = kwargs.get("strategy_id") or kwargs.get("sim_strategy_id")
    if not sim_id:
        return json.dumps({"status": "error", "error": "strategy_id required"}, ensure_ascii=False)

    try:
        row = DuckDBManager.execute_one(
            "SELECT MAX(cumulative_return_pct) as cum_ret, "
            "MIN(max_drawdown_pct) as max_dd, "
            "AVG(daily_return_pct) / NULLIF(STDDEV(daily_return_pct), 0) * SQRT(252) as sharpe "
            "FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
            [int(sim_id)],
        )
        trades_count_row = DuckDBManager.execute_one(
            "SELECT COUNT(*) FROM qd_sim_trade WHERE sim_strategy_id = ?",
            [int(sim_id)],
        )
        return json.dumps({
            "status": "ok",
            "cumulative_return_pct": row[0] if row else 0,
            "max_drawdown_pct": row[1] if row else 0,
            "sharpe_ratio": row[2] if row else 0,
            "total_trades": trades_count_row[0] if trades_count_row else 0,
        }, ensure_ascii=False)
    except Exception as exc:
        return json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False)
```

- [ ] **Step 2: Add sim strategy executor to app startup**

In `app/__init__.py`, in the `create_app()` function's `with app.app_context()` block, add after `restore_running_strategies()`:

```python
# Start sim strategy executor (no strategies auto-started; they start on user request)
try:
    get_sim_strategy_executor()
    logger.info("SimStrategyExecutor initialized")
except Exception as e:
    logger.warning(f"SimStrategyExecutor init skipped: {e}")
```

- [ ] **Step 3: Run all tests**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

- [ ] **Step 4: Commit**

```bash
git add backend_api_python/ && git commit -m "feat: integrate sim trading into Agent strategy_tool + Flask startup"
```

---

## Task 8: Final Verification + Cleanup

- [ ] **Step 1: Check for remaining PostgreSQL/Redis references**

```bash
grep -rn "SERIAL\|JSONB\|RETURNING\|DO \$\$" backend_api_python/app/services/sim_*.py
```

Expected: Zero results

- [ ] **Step 2: Verify app starts with sim trading routes**

```bash
cd backend_api_python && source .venv/bin/activate && python -c "
from app import create_app
app = create_app()
with app.test_client() as c:
    # Health check
    health = c.get('/api/health').get_json()
    assert health['status'] == 'healthy'
    # Sim trading routes
    resp = c.get('/api/sim-trading/sim-strategies')
    data = resp.get_json()
    assert data['code'] == 1
    # Create a sim strategy
    resp = c.post('/api/sim-trading/sim-strategies', json={
        'strategy_name': 'Test MACD', 'symbol': '600519', 'exchange': 'a_share'
    })
    data = resp.get_json()
    assert data['code'] == 1
    print('Sim trading API verified OK')
"
```

- [ ] **Step 3: Run full test suite**

```bash
pytest tests/ -v
```

Expected: 350+ passed

- [ ] **Step 4: Verify DuckDB schema includes all sim trading tables**

```bash
python -c "
from app.utils.db_duckdb import DuckDBManager
import tempfile, os
with tempfile.TemporaryDirectory() as d:
    DuckDBManager.init(os.path.join(d, 'test.duckdb'))
    DuckDBManager.init_schema()
    tables = DuckDBManager.execute('SELECT table_name FROM information_schema.tables')
    table_names = [t[0] for t in tables]
    for t in ['qd_sim_strategy', 'qd_sim_trade', 'qd_sim_position_snapshot', 'qd_signal_notification']:
        assert t in table_names, f'{t} missing'
    # Check commission config
    configs = DuckDBManager.execute('SELECT key FROM qd_config WHERE category = \"sim_trading\"')
    config_keys = [r[0] for r in configs]
    assert 'sim_commission_a_share_buy' in config_keys
    print('All sim trading tables + config verified')
"
```

- [ ] **Step 5: Commit any remaining cleanup**

```bash
git add -A backend_api_python/ && git commit -m "chore: Phase 3 final verification and cleanup"
```