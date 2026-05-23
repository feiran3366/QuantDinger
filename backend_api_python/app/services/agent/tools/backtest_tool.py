"""Backtest tool: bridge to Flask BacktestService for running, listing, and viewing backtest results."""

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


class BacktestTool(BaseTool):
    """Run backtest analysis, list past runs, or get detailed results."""

    name = "backtest"
    description = "运行回测分析，获取回测结果和绩效统计。支持运行新回测、列出历史回测、查看回测详情。"
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["run", "list", "detail"],
                "description": "操作类型: run=运行回测, list=列出历史回测, detail=查看回测详情",
            },
            "strategy_id": {
                "type": "string",
                "description": "策略ID (用于 run/detail)",
            },
            "indicator_id": {
                "type": "string",
                "description": "指标ID (用于 run/detail)",
            },
            "symbol": {
                "type": "string",
                "description": "交易品种代码 (如 BTC/USDT, AAPL)",
            },
            "market": {
                "type": "string",
                "description": "市场类型 (USStock, CNStock, HKStock, Forex, Futures)",
            },
            "timeframe": {
                "type": "string",
                "description": "K线周期 (1m, 5m, 15m, 30m, 1H, 4H, 1D)",
            },
            "start_date": {
                "type": "string",
                "description": "回测起始日期 (YYYY-MM-DD)",
            },
            "end_date": {
                "type": "string",
                "description": "回测结束日期 (YYYY-MM-DD)",
            },
            "run_id": {
                "type": "string",
                "description": "回测运行ID (用于 detail)",
            },
            "user_id": {
                "type": "string",
                "description": "用户ID (默认1)",
            },
        },
        "required": ["action"],
    }

    def execute(self, **kwargs: Any) -> str:
        """Execute a backtest action.

        Args:
            **kwargs: Must include action; other params depend on action.

        Returns:
            JSON string with result or error.
        """
        action = kwargs.get("action", "")
        user_id = int(kwargs.get("user_id", 1) or 1)

        if action == "run":
            return self._run_backtest(kwargs, user_id)
        if action == "list":
            return self._list_backtests(kwargs, user_id)
        if action == "detail":
            return self._detail_backtest(kwargs, user_id)
        return json.dumps({"status": "error", "error": f"Unknown action: {action}"}, ensure_ascii=False)

    def _run_backtest(self, kwargs: dict, user_id: int) -> str:
        """Run a new backtest via BacktestService."""
        from app.services.backtest import BacktestService

        service = BacktestService()
        symbol = kwargs.get("symbol", "")
        market = kwargs.get("market", "USStock")
        timeframe = kwargs.get("timeframe", "1D")
        start_date = kwargs.get("start_date", "")
        end_date = kwargs.get("end_date", "")
        indicator_id = kwargs.get("indicator_id")
        strategy_id = kwargs.get("strategy_id")

        if not symbol:
            return json.dumps({"status": "error", "error": "symbol is required for run action"}, ensure_ascii=False)
        if not start_date or not end_date:
            return json.dumps({"status": "error", "error": "start_date and end_date are required for run action"}, ensure_ascii=False)

        try:
            result = service.run_backtest(
                user_id=user_id,
                market=market,
                symbol=symbol,
                timeframe=timeframe,
                start_date_str=start_date,
                end_date_str=end_date,
                initial_capital=10000,
                commission=0.001,
                slippage=0.001,
                leverage=1,
                trade_direction="both",
                indicator_id=int(indicator_id) if indicator_id else None,
                strategy_id=int(strategy_id) if strategy_id else None,
            )
            if isinstance(result, dict):
                return json.dumps({"status": "ok", "result": result}, ensure_ascii=False)
            return json.dumps({"status": "ok", "result": str(result)}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("BacktestTool.run failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Backtest execution failed: {exc}"}, ensure_ascii=False)

    def _list_backtests(self, kwargs: dict, user_id: int) -> str:
        """List past backtest runs from DuckDB."""
        from app.utils.db_duckdb import DuckDBManager

        limit = min(int(kwargs.get("limit", 20) or 20), 100)
        try:
            rows = DuckDBManager.execute(
                "SELECT id, strategy_name, run_type, market, symbol, timeframe, "
                "start_date, end_date, status, created_at "
                "FROM qd_backtest_runs WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                [user_id, limit],
            )
            results = [
                {
                    "id": r[0],
                    "strategy_name": r[1],
                    "run_type": r[2],
                    "market": r[3],
                    "symbol": r[4],
                    "timeframe": r[5],
                    "start_date": r[6],
                    "end_date": r[7],
                    "status": r[8],
                    "created_at": str(r[9]),
                }
                for r in rows
            ]
            return json.dumps({"status": "ok", "count": len(results), "runs": results}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("BacktestTool.list failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to list backtests: {exc}"}, ensure_ascii=False)

    def _detail_backtest(self, kwargs: dict, user_id: int) -> str:
        """Get detailed backtest result by run_id."""
        from app.utils.db_duckdb import DuckDBManager

        run_id = kwargs.get("run_id")
        if not run_id:
            return json.dumps({"status": "error", "error": "run_id is required for detail action"}, ensure_ascii=False)

        try:
            row = DuckDBManager.execute_one(
                "SELECT id, strategy_name, run_type, market, symbol, timeframe, "
                "start_date, end_date, initial_capital, status, result_json, error_message, created_at "
                "FROM qd_backtest_runs WHERE id = ? AND user_id = ?",
                [int(run_id), user_id],
            )
            if not row:
                return json.dumps({"status": "error", "error": f"Backtest run {run_id} not found"}, ensure_ascii=False)

            result_json_raw = row[10]  # result_json column
            parsed_result = {}
            if result_json_raw:
                try:
                    parsed_result = json.loads(result_json_raw)
                except (json.JSONDecodeError, TypeError):
                    parsed_result = {"raw": str(result_json_raw)[:2000]}

            detail = {
                "id": row[0],
                "strategy_name": row[1],
                "run_type": row[2],
                "market": row[3],
                "symbol": row[4],
                "timeframe": row[5],
                "start_date": row[6],
                "end_date": row[7],
                "initial_capital": row[8],
                "status": row[9],
                "result": parsed_result,
                "error_message": row[11],
                "created_at": str(row[12]),
            }
            return json.dumps({"status": "ok", "detail": detail}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("BacktestTool.detail failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to get backtest detail: {exc}"}, ensure_ascii=False)