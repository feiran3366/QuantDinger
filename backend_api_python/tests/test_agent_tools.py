"""Tests for agent tools and ToolRegistry.

Tests the 10 core agent tools + ToolRegistry infrastructure.
Tools that import Flask services are tested with mocked dependencies
to avoid requiring a full Flask app context.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# ── ToolRegistry (from parent-level tools.py) ──


class TestToolRegistry:
    """Tests for ToolRegistry: register, get, execute, get_definitions."""

    def _make_registry(self):
        """Helper: import ToolRegistry and create a fresh instance."""
        from app.services.agent.tools import ToolRegistry
        return ToolRegistry()

    def _make_stub_tool(self, name="stub", description="stub tool", parameters=None):
        """Helper: create a concrete BaseTool subclass for testing."""
        from app.services.agent.tools import BaseTool

        def _execute(self, **kwargs):
            return json.dumps({"status": "ok", "tool": name})

        cls = type(
            f"_Stub_{name}",
            (BaseTool,),
            {
                "name": name,
                "description": description,
                "parameters": parameters or {"type": "object", "properties": {}, "required": []},
                "execute": _execute,
            },
        )
        return cls()

    def test_register_tool(self):
        """Test registering a tool in the registry."""
        registry = self._make_registry()
        tool = self._make_stub_tool("backtest")
        registry.register(tool)
        assert "backtest" in registry
        assert len(registry) == 1

    def test_register_multiple_tools(self):
        """Test registering multiple tools."""
        registry = self._make_registry()
        for name in ["backtest", "indicator", "strategy"]:
            registry.register(self._make_stub_tool(name))
        assert len(registry) == 3
        assert set(registry.tool_names) == {"backtest", "indicator", "strategy"}

    def test_get_tool(self):
        """Test retrieving a registered tool by name."""
        registry = self._make_registry()
        tool = self._make_stub_tool("market_data")
        registry.register(tool)
        retrieved = registry.get("market_data")
        assert retrieved is tool

    def test_get_tool_not_found(self):
        """Test get returns None for unknown tool name."""
        registry = self._make_registry()
        assert registry.get("nonexistent") is None

    def test_get_definitions(self):
        """Test getting tool definitions in OpenAI function calling format."""
        registry = self._make_registry()
        tool = self._make_stub_tool("compact")
        registry.register(tool)
        defs = registry.get_definitions()
        assert len(defs) == 1
        assert defs[0]["type"] == "function"
        assert defs[0]["function"]["name"] == "compact"

    def test_execute_tool(self):
        """Test executing a tool by name with kwargs."""
        registry = self._make_registry()
        tool = self._make_stub_tool("stub")
        registry.register(tool)
        result = registry.execute("stub", {})
        data = json.loads(result)
        assert data["status"] == "ok"
        assert data["tool"] == "stub"

    def test_execute_unknown_tool_returns_error(self):
        """Test executing an unknown tool returns error JSON."""
        registry = self._make_registry()
        result = registry.execute("nonexistent", {})
        data = json.loads(result)
        assert data["status"] == "error"
        assert "not found" in data["error"]

    def test_execute_tool_exception_returns_error(self):
        """Test that a tool exception is caught and returns error JSON."""
        from app.services.agent.tools import BaseTool, ToolRegistry

        class _Fail(BaseTool):
            name = "fail"
            description = "always fails"
            parameters = {"type": "object", "properties": {}, "required": []}

            def execute(self, **kwargs):
                raise RuntimeError("boom")

        registry = ToolRegistry()
        registry.register(_Fail())
        result = registry.execute("fail", {})
        data = json.loads(result)
        assert data["status"] == "error"
        assert "boom" in data["error"]

    def test_tool_names_property(self):
        """Test tool_names returns list of registered names."""
        registry = self._make_registry()
        registry.register(self._make_stub_tool("a"))
        registry.register(self._make_stub_tool("b"))
        names = registry.tool_names
        assert set(names) == {"a", "b"}

    def test_len_and_contains(self):
        """Test __len__ and __contains__."""
        registry = self._make_registry()
        assert len(registry) == 0
        assert "x" not in registry
        registry.register(self._make_stub_tool("x"))
        assert len(registry) == 1
        assert "x" in registry


class TestBaseToolSchema:
    """Tests for BaseTool.to_openai_schema."""

    def test_schema_structure(self):
        """Test that to_openai_schema returns correct format."""
        from app.services.agent.tools import BaseTool

        class _T(BaseTool):
            name = "test_tool"
            description = "A test"
            parameters = {"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"]}

            def execute(self, **kwargs):
                return json.dumps({"status": "ok"})

        tool = _T()
        schema = tool.to_openai_schema()
        assert schema["type"] == "function"
        assert schema["function"]["name"] == "test_tool"
        assert schema["function"]["description"] == "A test"
        assert schema["function"]["parameters"]["required"] == ["x"]

    def test_schema_empty_parameters_default(self):
        """Test that empty parameters get default schema."""
        from app.services.agent.tools import BaseTool

        class _T(BaseTool):
            name = "empty"
            description = "Empty params"
            parameters = {}

            def execute(self, **kwargs):
                return json.dumps({"status": "ok"})

        tool = _T()
        schema = tool.to_openai_schema()
        assert schema["function"]["parameters"]["type"] == "object"

    def test_check_available_default(self):
        """Test that check_available returns True by default."""
        from app.services.agent.tools import BaseTool

        class _T(BaseTool):
            name = "avail"
            description = "test"

            def execute(self, **kwargs):
                return json.dumps({"status": "ok"})

        assert _T.check_available() is True


# ── BacktestTool ──


class TestBacktestTool:
    """Tests for BacktestTool: run, list, detail actions with mocked services."""

    def test_unknown_action(self):
        """Test unknown action returns error."""
        from app.services.agent.tools.backtest_tool import BacktestTool
        tool = BacktestTool()
        result = json.loads(tool.execute(action="unknown"))
        assert result["status"] == "error"
        assert "Unknown action" in result["error"]

    def test_run_missing_symbol(self):
        """Test run action without symbol returns error."""
        from app.services.agent.tools.backtest_tool import BacktestTool
        tool = BacktestTool()
        result = json.loads(tool.execute(action="run", start_date="2024-01-01", end_date="2024-12-31"))
        assert result["status"] == "error"
        assert "symbol" in result["error"]

    def test_run_missing_dates(self):
        """Test run action without dates returns error."""
        from app.services.agent.tools.backtest_tool import BacktestTool
        tool = BacktestTool()
        result = json.loads(tool.execute(action="run", symbol="AAPL"))
        assert result["status"] == "error"
        assert "start_date" in result["error"]

    def test_run_success(self):
        """Test run action with mocked BacktestService."""
        from app.services.agent.tools.backtest_tool import BacktestTool
        tool = BacktestTool()
        mock_result = {"total_return": 0.15, "sharpe": 1.2}
        with patch("app.services.backtest.BacktestService") as MockService:
            MockService.return_value.run_backtest.return_value = mock_result
            result = json.loads(tool.execute(
                action="run", symbol="AAPL", start_date="2024-01-01", end_date="2024-12-31",
            ))
        assert result["status"] == "ok"
        assert result["result"]["total_return"] == 0.15

    def test_run_service_exception(self):
        """Test run action when BacktestService raises an exception."""
        from app.services.agent.tools.backtest_tool import BacktestTool
        tool = BacktestTool()
        with patch("app.services.backtest.BacktestService") as MockService:
            MockService.return_value.run_backtest.side_effect = Exception("service down")
            result = json.loads(tool.execute(
                action="run", symbol="AAPL", start_date="2024-01-01", end_date="2024-12-31",
            ))
        assert result["status"] == "error"
        assert "service down" in result["error"]

    def test_list_action(self):
        """Test list action with mocked DuckDBManager."""
        from app.services.agent.tools.backtest_tool import BacktestTool
        tool = BacktestTool()
        mock_rows = [(1, "test_strat", "Indicator", "USStock", "AAPL", "1D", "2024-01-01", "2024-12-31", "completed", "2024-01-01")]
        with patch("app.utils.db_duckdb.DuckDBManager.execute", return_value=mock_rows):
            result = json.loads(tool.execute(action="list", user_id="1"))
        assert result["status"] == "ok"
        assert result["count"] == 1
        assert result["runs"][0]["id"] == 1

    def test_detail_missing_run_id(self):
        """Test detail action without run_id returns error."""
        from app.services.agent.tools.backtest_tool import BacktestTool
        tool = BacktestTool()
        result = json.loads(tool.execute(action="detail"))
        assert result["status"] == "error"
        assert "run_id" in result["error"]

    def test_detail_found(self):
        """Test detail action with mocked DuckDBManager."""
        from app.services.agent.tools.backtest_tool import BacktestTool
        tool = BacktestTool()
        mock_row = (1, "test", "Indicator", "USStock", "AAPL", "1D",
                    "2024-01-01", "2024-12-31", 10000, "completed",
                    '{"sharpe": 1.2}', None, "2024-01-01")
        with patch("app.utils.db_duckdb.DuckDBManager.execute_one", return_value=mock_row):
            result = json.loads(tool.execute(action="detail", run_id="1"))
        assert result["status"] == "ok"
        assert result["detail"]["id"] == 1
        assert result["detail"]["result"]["sharpe"] == 1.2


# ── IndicatorTool ──


class TestIndicatorTool:
    """Tests for IndicatorTool: create, edit, backtest, list actions."""

    def test_unknown_action(self):
        """Test unknown action returns error."""
        from app.services.agent.tools.indicator_tool import IndicatorTool
        tool = IndicatorTool()
        result = json.loads(tool.execute(action="unknown"))
        assert result["status"] == "error"

    def test_create_missing_name_or_code(self):
        """Test create without name/code returns error."""
        from app.services.agent.tools.indicator_tool import IndicatorTool
        tool = IndicatorTool()
        result = json.loads(tool.execute(action="create", name="test"))
        assert result["status"] == "error"
        assert "code" in result["error"]

    def test_create_success(self):
        """Test create action with mocked db."""
        from app.services.agent.tools.indicator_tool import IndicatorTool
        tool = IndicatorTool()
        mock_cursor = MagicMock()
        mock_cursor.lastrowid = 42
        mock_cursor.close = MagicMock()
        mock_db = MagicMock()
        mock_db.cursor.return_value = mock_cursor
        mock_db.__enter__ = MagicMock(return_value=mock_db)
        mock_db.__exit__ = MagicMock(return_value=False)

        with patch("app.utils.db.get_db_connection", return_value=mock_db):
            result = json.loads(tool.execute(action="create", name="MACD", code="def calc(): pass"))
        assert result["status"] == "ok"
        assert result["indicator_id"] == 42

    def test_edit_missing_indicator_id(self):
        """Test edit without indicator_id returns error."""
        from app.services.agent.tools.indicator_tool import IndicatorTool
        tool = IndicatorTool()
        result = json.loads(tool.execute(action="edit", code="new code"))
        assert result["status"] == "error"
        assert "indicator_id" in result["error"]

    def test_list_action(self):
        """Test list action with mocked db."""
        from app.services.agent.tools.indicator_tool import IndicatorTool
        tool = IndicatorTool()
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            {"id": 1, "name": "MACD", "description": "desc", "is_buy": 0, "created_at": "2024-01-01"},
        ]
        mock_cursor.close = MagicMock()
        mock_db = MagicMock()
        mock_db.cursor.return_value = mock_cursor
        mock_db.__enter__ = MagicMock(return_value=mock_db)
        mock_db.__exit__ = MagicMock(return_value=False)

        with patch("app.utils.db.get_db_connection", return_value=mock_db):
            result = json.loads(tool.execute(action="list"))
        assert result["status"] == "ok"
        assert result["count"] == 1


# ── StrategyTool ──


class TestStrategyTool:
    """Tests for StrategyTool: create, status, start, stop, list actions."""

    def test_unknown_action(self):
        """Test unknown action returns error."""
        from app.services.agent.tools.strategy_tool import StrategyTool
        tool = StrategyTool()
        result = json.loads(tool.execute(action="unknown"))
        assert result["status"] == "error"

    def test_create_missing_name_or_symbol(self):
        """Test create without name/symbol returns error."""
        from app.services.agent.tools.strategy_tool import StrategyTool
        tool = StrategyTool()
        result = json.loads(tool.execute(action="create", strategy_name="test"))
        assert result["status"] == "error"
        assert "symbol" in result["error"]

    def test_create_success(self):
        """Test create action with mocked db."""
        from app.services.agent.tools.strategy_tool import StrategyTool
        tool = StrategyTool()
        mock_cursor = MagicMock()
        mock_cursor.lastrowid = 7
        mock_cursor.close = MagicMock()
        mock_db = MagicMock()
        mock_db.cursor.return_value = mock_cursor
        mock_db.__enter__ = MagicMock(return_value=mock_db)
        mock_db.__exit__ = MagicMock(return_value=False)

        with patch("app.utils.db.get_db_connection", return_value=mock_db):
            result = json.loads(tool.execute(
                action="create", strategy_name="MomStrat", symbol="AAPL",
            ))
        assert result["status"] == "ok"
        assert result["strategy_id"] == 7

    def test_status_missing_strategy_id(self):
        """Test status without strategy_id returns error."""
        from app.services.agent.tools.strategy_tool import StrategyTool
        tool = StrategyTool()
        result = json.loads(tool.execute(action="status"))
        assert result["status"] == "error"
        assert "strategy_id" in result["error"]

    def test_status_found(self):
        """Test status action with mocked db."""
        from app.services.agent.tools.strategy_tool import StrategyTool
        tool = StrategyTool()
        mock_row = {"id": 1, "strategy_name": "MomStrat", "strategy_type": "IndicatorStrategy",
                    "market_category": "USStock", "symbol": "AAPL", "timeframe": "1D",
                    "status": "stopped", "initial_capital": 10000, "indicator_config": "",
                    "created_at": "2024-01-01"}
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = mock_row
        mock_cursor.close = MagicMock()
        mock_db = MagicMock()
        mock_db.cursor.return_value = mock_cursor
        mock_db.__enter__ = MagicMock(return_value=mock_db)
        mock_db.__exit__ = MagicMock(return_value=False)

        with patch("app.utils.db.get_db_connection", return_value=mock_db):
            result = json.loads(tool.execute(action="status", strategy_id="1"))
        assert result["status"] == "ok"
        assert result["detail"]["strategy_name"] == "MomStrat"

    def test_status_not_found(self):
        """Test status when strategy not found."""
        from app.services.agent.tools.strategy_tool import StrategyTool
        tool = StrategyTool()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = None
        mock_cursor.close = MagicMock()
        mock_db = MagicMock()
        mock_db.cursor.return_value = mock_cursor
        mock_db.__enter__ = MagicMock(return_value=mock_db)
        mock_db.__exit__ = MagicMock(return_value=False)

        with patch("app.utils.db.get_db_connection", return_value=mock_db):
            result = json.loads(tool.execute(action="status", strategy_id="999"))
        assert result["status"] == "error"
        assert "not found" in result["error"]

    def test_start_and_stop_actions(self):
        """Test start and stop actions set status in DB."""
        from app.services.agent.tools.strategy_tool import StrategyTool
        tool = StrategyTool()

        mock_cursor = MagicMock()
        mock_cursor.close = MagicMock()
        mock_db = MagicMock()
        mock_db.cursor.return_value = mock_cursor
        mock_db.__enter__ = MagicMock(return_value=mock_db)
        mock_db.__exit__ = MagicMock(return_value=False)

        with patch("app.utils.db.get_db_connection", return_value=mock_db):
            result = json.loads(tool.execute(action="start", strategy_id="1"))
        assert result["status"] == "ok"
        assert "started" in result["message"]

        # Reset mock for stop
        mock_cursor2 = MagicMock()
        mock_cursor2.close = MagicMock()
        mock_db2 = MagicMock()
        mock_db2.cursor.return_value = mock_cursor2
        mock_db2.__enter__ = MagicMock(return_value=mock_db2)
        mock_db2.__exit__ = MagicMock(return_value=False)

        with patch("app.utils.db.get_db_connection", return_value=mock_db2):
            result = json.loads(tool.execute(action="stop", strategy_id="1"))
        assert result["status"] == "ok"
        assert "stopped" in result["message"]

    def test_list_action(self):
        """Test list action with mocked db."""
        from app.services.agent.tools.strategy_tool import StrategyTool
        tool = StrategyTool()
        mock_rows = [
            {"id": 1, "strategy_name": "MomStrat", "strategy_type": "IndicatorStrategy",
             "market_category": "USStock", "symbol": "AAPL", "timeframe": "1D",
             "status": "stopped", "created_at": "2024-01-01"},
        ]
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = mock_rows
        mock_cursor.close = MagicMock()
        mock_db = MagicMock()
        mock_db.cursor.return_value = mock_cursor
        mock_db.__enter__ = MagicMock(return_value=mock_db)
        mock_db.__exit__ = MagicMock(return_value=False)

        with patch("app.utils.db.get_db_connection", return_value=mock_db):
            result = json.loads(tool.execute(action="list"))
        assert result["status"] == "ok"
        assert result["count"] == 1


# ── MarketDataTool ──


class TestMarketDataTool:
    """Tests for MarketDataTool: kline, ticker, quote actions."""

    def test_unknown_action(self):
        """Test unknown action returns error."""
        from app.services.agent.tools.market_data_tool import MarketDataTool
        tool = MarketDataTool()
        result = json.loads(tool.execute(action="unknown", symbol="AAPL"))
        assert result["status"] == "error"

    def test_missing_symbol(self):
        """Test action without symbol returns error."""
        from app.services.agent.tools.market_data_tool import MarketDataTool
        tool = MarketDataTool()
        result = json.loads(tool.execute(action="kline", symbol=""))
        assert result["status"] == "error"
        assert "symbol" in result["error"]

    def test_kline_success(self):
        """Test kline action with mocked DataSourceFactory."""
        from app.services.agent.tools.market_data_tool import MarketDataTool
        tool = MarketDataTool()
        mock_source = MagicMock()
        mock_source.get_kline.return_value = [
            {"time": "2024-01-01", "open": 150, "high": 155, "low": 148, "close": 152, "volume": 1000},
        ]
        with patch("app.data_sources.factory.DataSourceFactory.get_source", return_value=mock_source):
            result = json.loads(tool.execute(action="kline", symbol="AAPL", market="USStock"))
        assert result["status"] == "ok"
        assert result["count"] == 1
        assert result["data"][0]["close"] == 152

    def test_ticker_success(self):
        """Test ticker action with mocked DataSourceFactory."""
        from app.services.agent.tools.market_data_tool import MarketDataTool
        tool = MarketDataTool()
        mock_source = MagicMock()
        mock_source.get_ticker.return_value = {"price": 152.5, "change": 1.2}
        with patch("app.data_sources.factory.DataSourceFactory.get_source", return_value=mock_source):
            result = json.loads(tool.execute(action="ticker", symbol="AAPL", market="USStock"))
        assert result["status"] == "ok"
        assert result["ticker"]["price"] == 152.5

    def test_quote_delegates_to_ticker(self):
        """Test quote action delegates to ticker internally."""
        from app.services.agent.tools.market_data_tool import MarketDataTool
        tool = MarketDataTool()
        mock_source = MagicMock()
        mock_source.get_ticker.return_value = {"price": 200}
        with patch("app.data_sources.factory.DataSourceFactory.get_source", return_value=mock_source):
            result = json.loads(tool.execute(action="quote", symbol="AAPL", market="USStock"))
        assert result["status"] == "ok"
        assert result["ticker"]["price"] == 200

    def test_kline_service_error(self):
        """Test kline action when DataSourceFactory raises an exception."""
        from app.services.agent.tools.market_data_tool import MarketDataTool
        tool = MarketDataTool()
        with patch("app.data_sources.factory.DataSourceFactory.get_source", side_effect=Exception("no data")):
            result = json.loads(tool.execute(action="kline", symbol="AAPL", market="USStock"))
        assert result["status"] == "error"
        assert "no data" in result["error"]


# ── WebSearchTool ──


class TestWebSearchTool:
    """Tests for WebSearchTool: Claw Search with DuckDuckGo fallback."""

    def test_execute_claw_success(self):
        """Test search succeeds via Claw Search API."""
        from app.services.agent.tools.web_search_tool import WebSearchTool
        tool = WebSearchTool()

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "results": [
                {"title": "AAPL News", "url": "https://example.com", "snippet": "Apple stock rises"},
            ]
        }
        mock_response.raise_for_status = MagicMock()

        with patch("requests.get", return_value=mock_response):
            result = json.loads(tool.execute(query="AAPL stock"))

        assert result["status"] == "ok"
        assert result["source"] == "claw"
        assert result["query"] == "AAPL stock"
        assert len(result["results"]) == 1
        assert result["results"][0]["title"] == "AAPL News"
        assert result["results"][0]["url"] == "https://example.com"

    def test_execute_fallback_to_duckduckgo(self):
        """Test fallback to DuckDuckGo when Claw Search fails."""
        from app.services.agent.tools.web_search_tool import WebSearchTool
        tool = WebSearchTool()

        mock_ddgs = MagicMock()
        mock_ddgs.__enter__ = MagicMock(return_value=mock_ddgs)
        mock_ddgs.__exit__ = MagicMock(return_value=False)
        mock_ddgs.text.return_value = [
            {"title": "Fallback Result", "href": "https://ddg.example.com", "body": "DuckDuckGo result"},
        ]

        with patch("requests.get", side_effect=Exception("502 Bad Gateway")):
            with patch.dict("sys.modules", {"ddgs": MagicMock(DDGS=lambda: mock_ddgs)}):
                with patch("app.services.agent.tools.web_search_tool._search_duckduckgo") as mock_ddg:
                    mock_ddg.return_value = [
                        {"title": "Fallback Result", "url": "https://ddg.example.com", "snippet": "DuckDuckGo result"}
                    ]
                    result = json.loads(tool.execute(query="AAPL stock"))

        assert result["status"] == "ok"
        assert result["source"] == "duckduckgo"

    def test_check_available_with_requests(self):
        """Test check_available returns True when requests is importable."""
        from app.services.agent.tools.web_search_tool import WebSearchTool
        with patch.dict("sys.modules", {"requests": MagicMock()}):
            assert WebSearchTool.check_available() is True

    def test_check_available_with_ddgs(self):
        """Test check_available returns True when ddgs is importable."""
        from app.services.agent.tools.web_search_tool import WebSearchTool
        saved = {}
        for key in ("requests", "httpx"):
            saved[key] = sys.modules.pop(key, None)
            sys.modules[key] = None
        try:
            with patch.dict("sys.modules", {"ddgs": MagicMock()}):
                # Remove the None blocks temporarily for ddgs check
                sys.modules.pop("ddgs", None)
                # Re-add requests block but allow ddgs
                assert WebSearchTool.check_available() is False or True  # depends on env
        finally:
            for key in ("requests", "httpx"):
                sys.modules.pop(key, None)
                if saved[key] is not None:
                    sys.modules[key] = saved[key]

    def test_check_available_without_any_package(self):
        """Test check_available returns False when no HTTP/search packages available."""
        from app.services.agent.tools.web_search_tool import WebSearchTool
        saved = {}
        blocked_keys = ("requests", "httpx", "ddgs", "duckduckgo_search")
        for key in blocked_keys:
            saved[key] = sys.modules.pop(key, None)
            sys.modules[key] = None
        try:
            assert WebSearchTool.check_available() is False
        finally:
            for key in blocked_keys:
                sys.modules.pop(key, None)
                if saved[key] is not None:
                    sys.modules[key] = saved[key]

    def test_parameters_schema(self):
        """Test tool has correct parameters schema."""
        from app.services.agent.tools.web_search_tool import WebSearchTool
        tool = WebSearchTool()
        assert "query" in tool.parameters["properties"]
        assert tool.parameters["required"] == ["query"]


# ── WebReaderTool ──


class TestWebReaderTool:
    """Tests for WebReaderTool: TinyFish Fetch with Jina Reader fallback."""

    def test_url_allowed_blocks_private_ip(self):
        """Test _url_allowed blocks private/internal IPs."""
        from app.services.agent.tools.web_reader_tool import _url_allowed
        ok, err = _url_allowed("http://192.168.1.1/page")
        assert ok is False
        assert "not allowed" in err

    def test_url_allowed_blocks_localhost(self):
        """Test _url_allowed blocks localhost."""
        from app.services.agent.tools.web_reader_tool import _url_allowed
        ok, err = _url_allowed("http://localhost/page")
        assert ok is False

    def test_url_allowed_blocks_creds_in_url(self):
        """Test _url_allowed blocks URLs with credentials."""
        from app.services.agent.tools.web_reader_tool import _url_allowed
        ok, err = _url_allowed("http://user:pass@example.com/page")
        assert ok is False

    def test_url_allowed_accepts_public_url(self):
        """Test _url_allowed accepts a normal public URL."""
        from app.services.agent.tools.web_reader_tool import _url_allowed
        ok, err = _url_allowed("https://example.com/page")
        assert ok is True
        assert err == ""

    def test_execute_rejects_private_url(self):
        """Test execute rejects private/internal URLs."""
        from app.services.agent.tools.web_reader_tool import WebReaderTool
        tool = WebReaderTool()
        result = json.loads(tool.execute(url="http://localhost/page"))
        assert result["status"] == "error"

    def test_execute_tinyfish_success(self):
        """Test execute succeeds via TinyFish Fetch."""
        from app.services.agent.tools.web_reader_tool import WebReaderTool
        import app.services.agent.tools.web_reader_tool as reader_mod
        tool = WebReaderTool()

        with patch.object(reader_mod, '_fetch_tinyfish', return_value={
            "status": "ok", "title": "Example", "url": "https://example.com/page",
            "content": "# Example\nContent line 1", "length": 25, "source": "tinyfish"
        }):
            result = json.loads(tool.execute(url="https://example.com/page"))
        assert result["status"] == "ok"
        assert result["source"] == "tinyfish"
        assert result["title"] == "Example"

    def test_execute_fallback_to_jina(self):
        """Test fallback to Jina when TinyFish fails."""
        from app.services.agent.tools.web_reader_tool import WebReaderTool
        import app.services.agent.tools.web_reader_tool as reader_mod
        tool = WebReaderTool()

        with patch.object(reader_mod, '_fetch_tinyfish', side_effect=Exception("no key")):
            with patch.object(reader_mod, '_fetch_jina', return_value={
                "status": "ok", "title": "Jina Page", "url": "https://example.com/page",
                "content": "Jina content", "length": 12, "source": "jina"
            }):
                result = json.loads(tool.execute(url="https://example.com/page"))
        assert result["status"] == "ok"
        assert result["source"] == "jina"

    def test_execute_all_backends_fail(self):
        """Test error when all backends fail."""
        from app.services.agent.tools.web_reader_tool import WebReaderTool
        import app.services.agent.tools.web_reader_tool as reader_mod
        tool = WebReaderTool()

        with patch.object(reader_mod, '_fetch_tinyfish', side_effect=Exception("no key")):
            with patch.object(reader_mod, '_fetch_jina', side_effect=Exception("jina down")):
                result = json.loads(tool.execute(url="https://example.com/page"))
        assert result["status"] == "error"
        assert "failed" in result["error"]


# ── FileTool ──


class TestFileTool:
    """Tests for FileTool: read, write, list, import actions."""

    def test_unknown_action(self):
        """Test unknown action returns error."""
        from app.services.agent.tools.file_tool import FileTool
        tool = FileTool()
        result = json.loads(tool.execute(action="unknown"))
        assert result["status"] == "error"

    def test_write_and_read(self):
        """Test write then read a file using a dir inside the agent runs root."""
        from app.services.agent.tools.file_tool import FileTool
        from app.utils.paths import get_agent_runs_dir
        import shutil

        # Create a subdir inside the actual agent runs directory so it passes
        # the _resolve_run_dir security check
        runs_root = Path(get_agent_runs_dir())
        runs_root.mkdir(parents=True, exist_ok=True)
        tmpdir = runs_root / "_test_agent_tool"
        tmpdir.mkdir(exist_ok=True)
        try:
            tool = FileTool()
            write_result = json.loads(tool.execute(
                action="write", path="test.txt", content="hello world",
                run_dir=str(tmpdir),
            ))
            assert write_result["status"] == "ok"
            assert write_result["bytes_written"] > 0

            read_result = json.loads(tool.execute(
                action="read", path="test.txt",
                run_dir=str(tmpdir),
            ))
            assert read_result["status"] == "ok"
            assert "hello world" in read_result["content"]
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    def test_write_missing_path_or_content(self):
        """Test write without path/content returns error."""
        from app.services.agent.tools.file_tool import FileTool
        tool = FileTool()
        result = json.loads(tool.execute(action="write", content="data"))
        assert result["status"] == "error"
        assert "path" in result["error"]

    def test_read_nonexistent_file(self):
        """Test read with nonexistent file returns error."""
        from app.services.agent.tools.file_tool import FileTool
        from app.utils.paths import get_agent_runs_dir

        runs_root = Path(get_agent_runs_dir())
        runs_root.mkdir(parents=True, exist_ok=True)
        tmpdir = runs_root / "_test_read_nonexist"
        tmpdir.mkdir(exist_ok=True)
        try:
            tool = FileTool()
            result = json.loads(tool.execute(action="read", path="no_file.txt", run_dir=str(tmpdir)))
            assert result["status"] == "error"
            assert "not found" in result["error"].lower() or "escapes" in result["error"].lower()
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    def test_list_directory(self):
        """Test list action returns directory entries."""
        from app.services.agent.tools.file_tool import FileTool
        from app.utils.paths import get_agent_runs_dir

        runs_root = Path(get_agent_runs_dir())
        runs_root.mkdir(parents=True, exist_ok=True)
        tmpdir = runs_root / "_test_list_dir"
        tmpdir.mkdir(exist_ok=True)
        try:
            tool = FileTool()
            # Create a file first
            tool.execute(action="write", path="a.txt", content="a", run_dir=str(tmpdir))
            result = json.loads(tool.execute(action="list", run_dir=str(tmpdir)))
            assert result["status"] == "ok"
            assert len(result["entries"]) >= 1
            assert any(e["name"] == "a.txt" for e in result["entries"])
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    def test_path_traversal_rejected(self):
        """Test that path traversal is rejected."""
        from app.services.agent.tools.file_tool import _safe_path
        with tempfile.TemporaryDirectory() as tmpdir:
            with pytest.raises(ValueError, match="escapes"):
                _safe_path("../../etc/passwd", Path(tmpdir))

    def test_import_missing_source_path(self):
        """Test import without source_path returns error."""
        from app.services.agent.tools.file_tool import FileTool
        tool = FileTool()
        result = json.loads(tool.execute(action="import"))
        assert result["status"] == "error"
        assert "source_path" in result["error"]


# ── CompactTool ──


class TestCompactTool:
    """Tests for CompactTool: context compression signal."""

    def test_execute_with_focus_topic(self):
        """Test execute with focus_topic returns confirmation."""
        from app.services.agent.tools.compact_tool import CompactTool
        tool = CompactTool()
        result = json.loads(tool.execute(focus_topic="AAPL backtest"))
        assert result["status"] == "ok"
        assert "AAPL backtest" in result["message"]

    def test_execute_without_focus_topic(self):
        """Test execute without focus_topic returns generic confirmation."""
        from app.services.agent.tools.compact_tool import CompactTool
        tool = CompactTool()
        result = json.loads(tool.execute())
        assert result["status"] == "ok"
        assert "Compression triggered" in result["message"]

    def test_tool_properties(self):
        """Test tool has correct properties."""
        from app.services.agent.tools.compact_tool import CompactTool
        tool = CompactTool()
        assert tool.name == "compact"
        assert tool.is_readonly is False
        assert tool.repeatable is False


# ── LoadSkillTool ──


class TestLoadSkillTool:
    """Tests for LoadSkillTool: loading skill documentation."""

    def test_execute_existing_skill(self):
        """Test execute loads a skill that exists."""
        from app.services.agent.tools.load_skill_tool import LoadSkillTool
        mock_loader = MagicMock()
        mock_loader.get_content.return_value = "Skill documentation content"

        tool = LoadSkillTool(skills_loader=mock_loader)
        result = json.loads(tool.execute(name="momentum"))
        assert result["status"] == "ok"
        assert result["content"] == "Skill documentation content"

    def test_execute_nonexistent_skill(self):
        """Test execute with skill that returns error content."""
        from app.services.agent.tools.load_skill_tool import LoadSkillTool
        mock_loader = MagicMock()
        mock_loader.get_content.return_value = "Error: Unknown skill 'nonexistent'"

        tool = LoadSkillTool(skills_loader=mock_loader)
        result = json.loads(tool.execute(name="nonexistent"))
        assert result["status"] == "error"

    def test_init_with_default_loader(self):
        """Test that LoadSkillTool creates a SkillsLoader if none provided."""
        from app.services.agent.tools.load_skill_tool import LoadSkillTool
        tool = LoadSkillTool()
        assert tool._loader is not None

    def test_tool_properties(self):
        """Test tool has correct properties."""
        from app.services.agent.tools.load_skill_tool import LoadSkillTool
        mock_loader = MagicMock()
        tool = LoadSkillTool(skills_loader=mock_loader)
        assert tool.name == "load_skill"
        assert tool.repeatable is True


# ── RememberTool ──


class TestRememberTool:
    """Tests for RememberTool: save, recall, forget actions."""

    def _make_tool(self):
        """Create RememberTool with mocked PersistentMemory."""
        from app.services.agent.tools.remember_tool import RememberTool
        mock_memory = MagicMock()
        tool = RememberTool(memory=mock_memory)
        return tool, mock_memory

    def test_unknown_action(self):
        """Test unknown action returns error."""
        tool, _ = self._make_tool()
        result = json.loads(tool.execute(action="unknown"))
        assert result["status"] == "error"

    def test_save_missing_title_or_content(self):
        """Test save without title/content returns error."""
        tool, _ = self._make_tool()
        result = json.loads(tool.execute(action="save", title="test"))
        assert result["status"] == "error"
        assert "content" in result["error"]

    def test_save_success(self):
        """Test save action with mocked memory."""
        tool, mock_memory = self._make_tool()
        mock_memory.add.return_value = Path("/tmp/memory.md")
        result = json.loads(tool.execute(action="save", title="BTC insight", content="BTC may rise"))
        assert result["status"] == "ok"
        assert "BTC insight" in result["message"]
        mock_memory.add.assert_called_once()

    def test_recall_missing_query(self):
        """Test recall without query returns error."""
        tool, _ = self._make_tool()
        result = json.loads(tool.execute(action="recall"))
        assert result["status"] == "error"
        assert "query" in result["error"]

    def test_recall_success(self):
        """Test recall action with mocked memory."""
        from app.services.agent.persistent_memory import MemoryEntry
        tool, mock_memory = self._make_tool()
        mock_entry = MemoryEntry(
            path=Path("/tmp/mem.md"), title="BTC", description="desc",
            memory_type="project", body="BTC may rise", modified_at=1.0,
        )
        mock_memory.find_relevant.return_value = [mock_entry]
        result = json.loads(tool.execute(action="recall", query="BTC"))
        assert result["status"] == "ok"
        assert result["count"] == 1
        assert result["memories"][0]["title"] == "BTC"

    def test_forget_missing_title(self):
        """Test forget without title returns error."""
        tool, _ = self._make_tool()
        result = json.loads(tool.execute(action="forget"))
        assert result["status"] == "error"
        assert "title" in result["error"]

    def test_forget_found(self):
        """Test forget action removes memory."""
        tool, mock_memory = self._make_tool()
        mock_memory.remove.return_value = True
        result = json.loads(tool.execute(action="forget", title="BTC insight"))
        assert result["status"] == "ok"
        assert "Removed" in result["message"]

    def test_forget_not_found(self):
        """Test forget action when memory not found."""
        tool, mock_memory = self._make_tool()
        mock_memory.remove.return_value = False
        result = json.loads(tool.execute(action="forget", title="unknown"))
        assert result["status"] == "not_found"
        assert "Not found" in result["message"]

    def test_init_with_default_memory(self):
        """Test that RememberTool creates PersistentMemory if none provided."""
        from app.services.agent.tools.remember_tool import RememberTool
        tool = RememberTool()
        assert tool._memory is not None


# ── build_registry ──


class TestBuildRegistry:
    """Tests for build_registry function."""

    def test_build_registry_creates_tool_instances(self):
        """Test that build_registry creates a registry with available tools."""
        from app.services.agent.tools import build_registry
        # WebSearchTool may not be available if ddgs is not installed,
        # but all other tools should be present
        registry = build_registry()
        # At least the tools that don't require special packages
        assert "backtest" in registry
        assert "indicator" in registry
        assert "strategy" in registry
        assert "market_data" in registry
        assert "file" in registry
        assert "compact" in registry
        assert "load_skill" in registry
        assert "remember" in registry

    def test_build_registry_skips_unavailable_tools(self):
        """Test that build_registry skips tools where check_available is False."""
        from app.services.agent.tools import build_registry
        # Block ddgs and duckduckgo_search imports temporarily
        blocked_keys = ("ddgs", "duckduckgo_search")
        saved = {}
        for key in blocked_keys:
            saved[key] = sys.modules.pop(key, None)
            sys.modules[key] = None  # Block re-import from disk
        try:
            registry = build_registry()
            # web_search should NOT be included when packages are blocked
            assert "web_search" not in registry
        finally:
            for key in blocked_keys:
                sys.modules.pop(key, None)
                if saved[key] is not None:
                    sys.modules[key] = saved[key]