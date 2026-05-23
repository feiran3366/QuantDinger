"""Market data tool: bridge to data sources for fetching kline, ticker, and quote data."""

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


class MarketDataTool(BaseTool):
    """Fetch market data for A-shares, HK stocks, US stocks, forex, and futures."""

    name = "market_data"
    description = "获取A股、港股、美股、外汇、期货行情数据（K线、实时报价）。支持获取K线数据、实时报价、行情快照。"
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["kline", "ticker", "quote"],
                "description": "操作类型: kline=获取K线数据, ticker=获取实时报价, quote=行情快照",
            },
            "symbol": {
                "type": "string",
                "description": "交易品种代码 (如 AAPL, 600519, 0700.HK)",
            },
            "market": {
                "type": "string",
                "enum": ["USStock", "CNStock", "HKStock", "Forex", "Futures"],
                "description": "市场类型",
            },
            "timeframe": {
                "type": "string",
                "description": "K线周期 (1m, 5m, 15m, 30m, 1H, 4H, 1D, 1W)",
            },
            "limit": {
                "type": "integer",
                "description": "数据条数 (默认300, 最大1000)",
                "default": 300,
            },
            "start_date": {
                "type": "string",
                "description": "起始日期 (YYYY-MM-DD, 用于 kline)",
            },
            "end_date": {
                "type": "string",
                "description": "结束日期 (YYYY-MM-DD, 用于 kline)",
            },
        },
        "required": ["action", "symbol", "market"],
    }
    repeatable = True

    def execute(self, **kwargs: Any) -> str:
        """Execute a market data action.

        Args:
            **kwargs: Must include action, symbol, and market.

        Returns:
            JSON string with result or error.
        """
        action = kwargs.get("action", "")
        symbol = kwargs.get("symbol", "")
        market = kwargs.get("market", "USStock")

        if not symbol:
            return json.dumps({"status": "error", "error": "symbol is required"}, ensure_ascii=False)

        if action == "kline":
            return self._get_kline(kwargs, symbol, market)
        if action == "ticker":
            return self._get_ticker(symbol, market)
        if action == "quote":
            return self._get_quote(symbol, market)
        return json.dumps({"status": "error", "error": f"Unknown action: {action}"}, ensure_ascii=False)

    def _get_kline(self, kwargs: dict, symbol: str, market: str) -> str:
        """Fetch kline data from the appropriate data source."""
        from app.data_sources.factory import DataSourceFactory

        timeframe = kwargs.get("timeframe", "1D")
        limit = min(int(kwargs.get("limit", 300) or 300), 1000)

        try:
            source = DataSourceFactory.get_source(market)
            kline_data = source.get_kline(
                symbol=symbol,
                timeframe=timeframe,
                limit=limit,
            )
            # Trim to essential fields to keep response manageable
            trimmed = [
                {
                    "time": item.get("time"),
                    "open": item.get("open"),
                    "high": item.get("high"),
                    "low": item.get("low"),
                    "close": item.get("close"),
                    "volume": item.get("volume"),
                }
                for item in kline_data
            ]
            return json.dumps(
                {"status": "ok", "symbol": symbol, "market": market, "timeframe": timeframe, "count": len(trimmed), "data": trimmed},
                ensure_ascii=False,
            )
        except Exception as exc:
            logger.warning("MarketDataTool.kline failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to fetch kline: {exc}"}, ensure_ascii=False)

    def _get_ticker(self, symbol: str, market: str) -> str:
        """Fetch real-time ticker data."""
        from app.data_sources.factory import DataSourceFactory

        try:
            source = DataSourceFactory.get_source(market)
            ticker = source.get_ticker(symbol)
            return json.dumps({"status": "ok", "symbol": symbol, "market": market, "ticker": ticker}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("MarketDataTool.ticker failed: %s", exc)
            return json.dumps({"status": "error", "error": f"Failed to fetch ticker: {exc}"}, ensure_ascii=False)

    def _get_quote(self, symbol: str, market: str) -> str:
        """Fetch a quick quote snapshot (same as ticker but with a different label)."""
        return self._get_ticker(symbol, market)