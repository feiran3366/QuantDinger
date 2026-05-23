"""Indicator tool: bridge to Flask indicator service for creating, editing, backtesting, and listing indicators."""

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


class IndicatorTool(BaseTool):
    """Create, edit, backtest, and list quantitative indicators."""

    name = "indicator"
    description = "创建、编辑、回测、列出量化指标。支持创建新指标、编辑指标代码、回测指标表现、列出已有指标。"
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["create", "edit", "backtest", "list"],
                "description": "操作类型: create=创建指标, edit=编辑指标, backtest=回测指标, list=列出指标",
            },
            "name": {
                "type": "string",
                "description": "指标名称 (用于 create)",
            },
            "description": {
                "type": "string",
                "description": "指标描述 (用于 create)",
            },
            "code": {
                "type": "string",
                "description": "指标Python代码 (用于 create/edit)",
            },
            "indicator_id": {
                "type": "string",
                "description": "指标ID (用于 edit/backtest)",
            },
            "symbol": {
                "type": "string",
                "description": "交易品种代码 (用于 backtest)",
            },
            "market": {
                "type": "string",
                "description": "市场类型 (用于 backtest, 如 USStock)",
            },
            "timeframe": {
                "type": "string",
                "description": "K线周期 (用于 backtest)",
            },
            "start_date": {
                "type": "string",
                "description": "回测起始日期 (用于 backtest)",
            },
            "end_date": {
                "type": "string",
                "description": "回测结束日期 (用于 backtest)",
            },
            "user_id": {
                "type": "string",
                "description": "用户ID (默认1)",
            },
        },
        "required": ["action"],
    }

    def execute(self, **kwargs: Any) -> str:
        """Execute an indicator action.

        Args:
            **kwargs: Must include action; other params depend on action.

        Returns:
            JSON string with result or error.
        """
        action = kwargs.get("action", "")
        user_id = int(kwargs.get("user_id", 1) or 1)

        if action == "create":
            return self._create_indicator(kwargs, user_id)
        if action == "edit":
            return self._edit_indicator(kwargs, user_id)
        if action == "backtest":
            return self._backtest_indicator(kwargs, user_id)
        if action == "list":
            return self._list_indicators(kwargs, user_id)
        return json.dumps({"status": "error", "error": f"Unknown action: {action}"}, ensure_ascii=False)

    def _create_indicator(self, kwargs: dict, user_id: int) -> str:
        """Create a new indicator."""
        from app.utils.db import get_db_connection

        name = kwargs.get("name", "")
        code = kwargs.get("code", "")
        description = kwargs.get("description", "")

        if not name or not code:
            return json.dumps({"status": "error", "error": "name and code are required for create action"}, ensure_ascii=False)

        try:
            with get_db_connection() as db:
                cur = db.cursor()
                cur.execute(
                    "INSERT INTO qd_indicators (user_id, name, code, description, is_buy, end_time, created_at) "
                    "VALUES (?, ?, ?, ?, 0, 1, NOW())",
                    [user_id, name, code, description],
                )
                indicator_id = cur.lastrowid
                db.commit()
                cur.close()
            return json.dumps({"status": "ok", "indicator_id": indicator_id, "name": name}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("IndicatorTool.create failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to create indicator: {exc}"}, ensure_ascii=False)

    def _edit_indicator(self, kwargs: dict, user_id: int) -> str:
        """Edit an existing indicator's code or metadata."""
        from app.utils.db import get_db_connection

        indicator_id = kwargs.get("indicator_id")
        if not indicator_id:
            return json.dumps({"status": "error", "error": "indicator_id is required for edit action"}, ensure_ascii=False)

        code = kwargs.get("code")
        name = kwargs.get("name")
        description = kwargs.get("description")

        try:
            with get_db_connection() as db:
                cur = db.cursor()
                updates = []
                params = []
                if code is not None:
                    updates.append("code = ?")
                    params.append(code)
                if name is not None:
                    updates.append("name = ?")
                    params.append(name)
                if description is not None:
                    updates.append("description = ?")
                    params.append(description)

                if not updates:
                    return json.dumps({"status": "error", "error": "At least one field to update is required"}, ensure_ascii=False)

                updates.append("updated_at = NOW()")
                params.append(int(indicator_id))
                params.append(user_id)

                sql = f"UPDATE qd_indicators SET {', '.join(updates)} WHERE id = ? AND user_id = ?"
                cur.execute(sql, params)
                db.commit()
                cur.close()
            return json.dumps({"status": "ok", "indicator_id": indicator_id}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("IndicatorTool.edit failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to edit indicator: {exc}"}, ensure_ascii=False)

    def _backtest_indicator(self, kwargs: dict, user_id: int) -> str:
        """Backtest an indicator by delegating to BacktestTool.run."""
        indicator_id = kwargs.get("indicator_id")
        if not indicator_id:
            return json.dumps({"status": "error", "error": "indicator_id is required for backtest action"}, ensure_ascii=False)

        # Delegate to BacktestService with the indicator_id
        from app.services.backtest import BacktestService

        service = BacktestService()
        symbol = kwargs.get("symbol", "AAPL")
        market = kwargs.get("market", "USStock")
        timeframe = kwargs.get("timeframe", "1D")
        start_date = kwargs.get("start_date", "")
        end_date = kwargs.get("end_date", "")

        if not start_date or not end_date:
            return json.dumps({"status": "error", "error": "start_date and end_date required for backtest action"}, ensure_ascii=False)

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
                indicator_id=int(indicator_id),
            )
            if isinstance(result, dict):
                return json.dumps({"status": "ok", "result": result}, ensure_ascii=False)
            return json.dumps({"status": "ok", "result": str(result)}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("IndicatorTool.backtest failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Indicator backtest failed: {exc}"}, ensure_ascii=False)

    def _list_indicators(self, kwargs: dict, user_id: int) -> str:
        """List indicators for the current user."""
        from app.utils.db import get_db_connection

        limit = min(int(kwargs.get("limit", 20) or 20), 100)

        try:
            with get_db_connection() as db:
                cur = db.cursor()
                cur.execute(
                    "SELECT id, name, description, is_buy, created_at "
                    "FROM qd_indicators WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                    [user_id, limit],
                )
                rows = cur.fetchall()
                cur.close()

            results = [
                {
                    "id": row.get("id"),
                    "name": row.get("name", ""),
                    "description": row.get("description", ""),
                    "is_buy": row.get("is_buy", 0),
                    "created_at": str(row.get("created_at", "")),
                }
                for row in rows
            ]
            return json.dumps({"status": "ok", "count": len(results), "indicators": results}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("IndicatorTool.list failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to list indicators: {exc}"}, ensure_ascii=False)