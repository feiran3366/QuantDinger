"""Strategy tool: bridge to Flask StrategyService for creating, monitoring, and controlling trading strategies."""

from __future__ import annotations

import json
import logging
from typing import Any

import importlib.util
import sys
from pathlib import Path

# Import BaseTool from the parent-level tools.py via importlib to avoid
# circular import (the sub-package __init__.py shadows the parent module).
_parent_mod_path = Path(__file__).resolve().parent.parent / "tools.py"
_spec = importlib.util.spec_from_file_location("_axiquant_agent_tools_base", str(_parent_mod_path))
_parent_mod = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("_axiquant_agent_tools_base", _parent_mod)
_spec.loader.exec_module(_parent_mod)
BaseTool = _parent_mod.BaseTool

logger = logging.getLogger(__name__)


class StrategyTool(BaseTool):
    """Create simulated strategies, view strategy status, start/stop monitoring."""

    name = "strategy"
    description = "创建模拟策略、查看策略状态、启动停止监控。支持创建策略、查看策略详情、启动/停止策略、列出策略。"
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["create", "status", "start", "stop", "list"],
                "description": "操作类型: create=创建策略, status=查看状态, start=启动策略, stop=停止策略, list=列出策略",
            },
            "strategy_id": {
                "type": "string",
                "description": "策略ID (用于 status/start/stop)",
            },
            "strategy_name": {
                "type": "string",
                "description": "策略名称 (用于 create)",
            },
            "indicator_id": {
                "type": "string",
                "description": "关联指标ID (用于 create)",
            },
            "symbol": {
                "type": "string",
                "description": "交易品种代码 (如 AAPL, BTC/USDT)",
            },
            "market": {
                "type": "string",
                "description": "市场类型 (如 USStock, CNStock)",
            },
            "timeframe": {
                "type": "string",
                "description": "K线周期 (如 1D, 1H)",
            },
            "user_id": {
                "type": "string",
                "description": "用户ID (默认1)",
            },
        },
        "required": ["action"],
    }

    def execute(self, **kwargs: Any) -> str:
        """Execute a strategy action.

        Args:
            **kwargs: Must include action; other params depend on action.

        Returns:
            JSON string with result or error.
        """
        action = kwargs.get("action", "")
        user_id = int(kwargs.get("user_id", 1) or 1)

        if action == "create":
            return self._create_strategy(kwargs, user_id)
        if action == "status":
            return self._strategy_status(kwargs, user_id)
        if action == "start":
            return self._start_strategy(kwargs, user_id)
        if action == "stop":
            return self._stop_strategy(kwargs, user_id)
        if action == "list":
            return self._list_strategies(kwargs, user_id)
        return json.dumps({"status": "error", "error": f"Unknown action: {action}"}, ensure_ascii=False)

    def _create_strategy(self, kwargs: dict, user_id: int) -> str:
        """Create a new trading strategy."""
        from app.utils.db import get_db_connection

        strategy_name = kwargs.get("strategy_name", "")
        symbol = kwargs.get("symbol", "")
        market = kwargs.get("market", "USStock")
        timeframe = kwargs.get("timeframe", "1D")
        indicator_id = kwargs.get("indicator_id")

        if not strategy_name or not symbol:
            return json.dumps({"status": "error", "error": "strategy_name and symbol are required for create action"}, ensure_ascii=False)

        try:
            with get_db_connection() as db:
                cur = db.cursor()
                indicator_config = ""
                if indicator_id:
                    indicator_config = json.dumps({"indicator_id": int(indicator_id)})

                cur.execute(
                    "INSERT INTO qd_strategies_trading "
                    "(user_id, strategy_name, strategy_type, market_category, symbol, timeframe, "
                    "status, indicator_config, created_at) "
                    "VALUES (?, ?, 'IndicatorStrategy', ?, ?, ?, 'stopped', ?, NOW())",
                    [user_id, strategy_name, market, symbol, timeframe, indicator_config],
                )
                strategy_id = cur.lastrowid
                db.commit()
                cur.close()
            return json.dumps({"status": "ok", "strategy_id": strategy_id, "strategy_name": strategy_name}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("StrategyTool.create failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to create strategy: {exc}"}, ensure_ascii=False)

    def _strategy_status(self, kwargs: dict, user_id: int) -> str:
        """Get strategy status and details."""
        from app.utils.db import get_db_connection

        strategy_id = kwargs.get("strategy_id")
        if not strategy_id:
            return json.dumps({"status": "error", "error": "strategy_id is required for status action"}, ensure_ascii=False)

        try:
            with get_db_connection() as db:
                cur = db.cursor()
                cur.execute(
                    "SELECT id, strategy_name, strategy_type, market_category, symbol, timeframe, "
                    "status, initial_capital, indicator_config, created_at "
                    "FROM qd_strategies_trading WHERE id = ? AND user_id = ?",
                    [int(strategy_id), user_id],
                )
                row = cur.fetchone()
                cur.close()

            if not row:
                return json.dumps({"status": "error", "error": f"Strategy {strategy_id} not found"}, ensure_ascii=False)

            detail = {
                "id": row.get("id"),
                "strategy_name": row.get("strategy_name", ""),
                "strategy_type": row.get("strategy_type", ""),
                "market_category": row.get("market_category", ""),
                "symbol": row.get("symbol", ""),
                "timeframe": row.get("timeframe", ""),
                "status": row.get("status", ""),
                "initial_capital": row.get("initial_capital", 0),
                "indicator_config": row.get("indicator_config", ""),
                "created_at": str(row.get("created_at", "")),
            }
            return json.dumps({"status": "ok", "detail": detail}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("StrategyTool.status failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to get strategy status: {exc}"}, ensure_ascii=False)

    def _start_strategy(self, kwargs: dict, user_id: int) -> str:
        """Start a strategy (set status to running)."""
        from app.utils.db import get_db_connection

        strategy_id = kwargs.get("strategy_id")
        if not strategy_id:
            return json.dumps({"status": "error", "error": "strategy_id is required for start action"}, ensure_ascii=False)

        try:
            with get_db_connection() as db:
                cur = db.cursor()
                cur.execute(
                    "UPDATE qd_strategies_trading SET status = 'running', updated_at = NOW() "
                    "WHERE id = ? AND user_id = ?",
                    [int(strategy_id), user_id],
                )
                db.commit()
                cur.close()
            return json.dumps({"status": "ok", "message": f"Strategy {strategy_id} started"}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("StrategyTool.start failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to start strategy: {exc}"}, ensure_ascii=False)

    def _stop_strategy(self, kwargs: dict, user_id: int) -> str:
        """Stop a strategy (set status to stopped)."""
        from app.utils.db import get_db_connection

        strategy_id = kwargs.get("strategy_id")
        if not strategy_id:
            return json.dumps({"status": "error", "error": "strategy_id is required for stop action"}, ensure_ascii=False)

        try:
            with get_db_connection() as db:
                cur = db.cursor()
                cur.execute(
                    "UPDATE qd_strategies_trading SET status = 'stopped', updated_at = NOW() "
                    "WHERE id = ? AND user_id = ?",
                    [int(strategy_id), user_id],
                )
                db.commit()
                cur.close()
            return json.dumps({"status": "ok", "message": f"Strategy {strategy_id} stopped"}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("StrategyTool.stop failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to stop strategy: {exc}"}, ensure_ascii=False)

    def _list_strategies(self, kwargs: dict, user_id: int) -> str:
        """List strategies for the current user."""
        from app.utils.db import get_db_connection

        limit = min(int(kwargs.get("limit", 20) or 20), 100)

        try:
            with get_db_connection() as db:
                cur = db.cursor()
                cur.execute(
                    "SELECT id, strategy_name, strategy_type, market_category, symbol, timeframe, "
                    "status, created_at "
                    "FROM qd_strategies_trading WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                    [user_id, limit],
                )
                rows = cur.fetchall()
                cur.close()

            results = [
                {
                    "id": row.get("id"),
                    "strategy_name": row.get("strategy_name", ""),
                    "strategy_type": row.get("strategy_type", ""),
                    "market_category": row.get("market_category", ""),
                    "symbol": row.get("symbol", ""),
                    "timeframe": row.get("timeframe", ""),
                    "status": row.get("status", ""),
                    "created_at": str(row.get("created_at", "")),
                }
                for row in rows
            ]
            return json.dumps({"status": "ok", "count": len(results), "strategies": results}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("StrategyTool.list failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to list strategies: {exc}"}, ensure_ascii=False)