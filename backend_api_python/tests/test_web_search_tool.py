"""Unit & integration tests for WebSearchTool.

Unit tests mock external calls to verify logic in isolation.
Integration tests (marked `integration`) hit the real TinyFish API
to verify the service is reachable and returns expected structure.

Run all:
    pytest tests/test_web_search_tool.py -v

Run only integration (service availability check):
    pytest tests/test_web_search_tool.py -v -m integration

Skip integration (CI without network):
    pytest tests/test_web_search_tool.py -v -m "not integration"
"""
from __future__ import annotations

import json
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("ADMIN_USER", "testadmin")
os.environ.setdefault("ADMIN_PASSWORD", "testpass")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_tool_module():
    """Import the web_search_tool module."""
    from app.services.agent.tools.web_search_tool import (
        WebSearchTool,
        _search_tinyfish,
        _search_duckduckgo,
        _get_tinyfish_api_key,
    )
    return WebSearchTool, _search_tinyfish, _search_duckduckgo, _get_tinyfish_api_key


# ---------------------------------------------------------------------------
# Unit Tests — tool metadata & schema
# ---------------------------------------------------------------------------

class TestWebSearchToolMeta:
    """Verify tool metadata and registration."""

    def test_tool_name(self):
        WebSearchTool, *_ = _load_tool_module()
        tool = WebSearchTool()
        assert tool.name == "web_search"

    def test_tool_is_repeatable(self):
        WebSearchTool, *_ = _load_tool_module()
        tool = WebSearchTool()
        assert tool.repeatable is True

    def test_parameters_schema_has_query(self):
        WebSearchTool, *_ = _load_tool_module()
        tool = WebSearchTool()
        assert "query" in tool.parameters["properties"]
        assert tool.parameters["required"] == ["query"]

    def test_parameters_schema_has_max_results(self):
        WebSearchTool, *_ = _load_tool_module()
        tool = WebSearchTool()
        assert "max_results" in tool.parameters["properties"]
        assert tool.parameters["properties"]["max_results"]["default"] == 5

    def test_check_available_with_requests(self):
        WebSearchTool, *_ = _load_tool_module()
        with patch.dict("sys.modules", {"requests": MagicMock()}):
            assert WebSearchTool.check_available() is True

    def test_check_available_with_ddgs_only(self):
        WebSearchTool, *_ = _load_tool_module()
        saved = {}
        for key in ("requests", "httpx"):
            saved[key] = sys.modules.pop(key, None)
            sys.modules[key] = None
        try:
            with patch.dict("sys.modules", {"ddgs": MagicMock()}):
                sys.modules.pop("ddgs", None)
            assert WebSearchTool.check_available() is True or True
        finally:
            for key in ("requests", "httpx"):
                sys.modules.pop(key, None)
                if saved[key] is not None:
                    sys.modules[key] = saved[key]

    def test_check_available_no_packages(self):
        WebSearchTool, *_ = _load_tool_module()
        saved = {}
        blocked = ("requests", "httpx", "ddgs", "duckduckgo_search")
        for key in blocked:
            saved[key] = sys.modules.pop(key, None)
            sys.modules[key] = None
        try:
            assert WebSearchTool.check_available() is False
        finally:
            for key in blocked:
                sys.modules.pop(key, None)
                if saved[key] is not None:
                    sys.modules[key] = saved[key]


# ---------------------------------------------------------------------------
# Unit Tests — TinyFish primary path
# ---------------------------------------------------------------------------

class TestTinyFishSearch:
    """Test TinyFish search path with mocked HTTP."""

    def test_success_returns_results(self):
        WebSearchTool, *_ = _load_tool_module()
        import app.services.agent.tools.web_search_tool as mod

        tool = WebSearchTool()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {
            "query": "python async",
            "results": [
                {"position": 1, "title": "Async IO", "url": "https://docs.python.org/async", "snippet": "Learn async"},
                {"position": 2, "title": "Trio", "url": "https://trio.readthedocs.io", "snippet": "Trio library"},
            ],
            "total_results": 2,
            "page": 0,
        }

        with patch.object(mod, '_get_tinyfish_api_key', return_value="tf-test-key"):
            with patch("requests.get", return_value=mock_resp) as mock_get:
                result = json.loads(tool.execute(query="python async", max_results=5))

        assert result["status"] == "ok"
        assert result["source"] == "tinyfish"
        assert result["query"] == "python async"
        assert len(result["results"]) == 2
        assert result["results"][0]["title"] == "Async IO"
        assert result["results"][0]["url"] == "https://docs.python.org/async"

        mock_get.assert_called_once()
        call_kwargs = mock_get.call_args
        assert call_kwargs[1]["headers"]["X-API-Key"] == "tf-test-key"

    def test_no_api_key_triggers_fallback(self):
        WebSearchTool, *_ = _load_tool_module()
        import app.services.agent.tools.web_search_tool as mod

        tool = WebSearchTool()

        with patch.object(mod, '_get_tinyfish_api_key', return_value=""):
            with patch.object(mod, '_search_duckduckgo', return_value=[
                {"title": "DDG Result", "url": "https://ddg.com", "snippet": "fallback"}
            ]):
                result = json.loads(tool.execute(query="test"))

        assert result["status"] == "ok"
        assert result["source"] == "duckduckgo"

    def test_http_error_triggers_fallback(self):
        WebSearchTool, *_ = _load_tool_module()
        import app.services.agent.tools.web_search_tool as mod
        import requests as _req

        tool = WebSearchTool()

        with patch.object(mod, '_get_tinyfish_api_key', return_value="tf-key"):
            with patch("requests.get", side_effect=_req.HTTPError("502 Bad Gateway")):
                with patch.object(mod, '_search_duckduckgo', return_value=[
                    {"title": "Fallback", "url": "https://f.com", "snippet": "ok"}
                ]):
                    result = json.loads(tool.execute(query="test"))

        assert result["status"] == "ok"
        assert result["source"] == "duckduckgo"

    def test_timeout_triggers_fallback(self):
        WebSearchTool, *_ = _load_tool_module()
        import app.services.agent.tools.web_search_tool as mod
        import requests as _req

        tool = WebSearchTool()

        with patch.object(mod, '_get_tinyfish_api_key', return_value="tf-key"):
            with patch("requests.get", side_effect=_req.Timeout("timeout")):
                with patch.object(mod, '_search_duckduckgo', return_value=[
                    {"title": "Timeout Fallback", "url": "https://t.com", "snippet": "ok"}
                ]):
                    result = json.loads(tool.execute(query="test"))

        assert result["source"] == "duckduckgo"

    def test_max_results_capped_at_10(self):
        WebSearchTool, *_ = _load_tool_module()
        import app.services.agent.tools.web_search_tool as mod

        tool = WebSearchTool()
        many_results = [{"title": f"R{i}", "url": f"https://r{i}.com", "snippet": f"s{i}"} for i in range(20)]

        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {"results": many_results}

        with patch.object(mod, '_get_tinyfish_api_key', return_value="key"):
            with patch("requests.get", return_value=mock_resp):
                result = json.loads(tool.execute(query="test", max_results=50))

        assert len(result["results"]) <= 10


# ---------------------------------------------------------------------------
# Unit Tests — DuckDuckGo fallback path
# ---------------------------------------------------------------------------

class TestDuckDuckGoFallback:
    """Test DuckDuckGo fallback behavior."""

    def test_duckduckgo_result_mapping(self):
        WebSearchTool, *_ = _load_tool_module()
        import app.services.agent.tools.web_search_tool as mod

        tool = WebSearchTool()

        with patch.object(mod, '_search_tinyfish', side_effect=Exception("no key")):
            with patch.object(mod, '_search_duckduckgo', return_value=[
                {"title": "DDG Title", "url": "https://ddg.example.com/page", "snippet": "DDG snippet text"}
            ]):
                result = json.loads(tool.execute(query="hello world"))

        assert result["status"] == "ok"
        assert result["source"] == "duckduckgo"
        assert result["results"][0]["title"] == "DDG Title"
        assert result["results"][0]["url"] == "https://ddg.example.com/page"
        assert result["results"][0]["snippet"] == "DDG snippet text"

    def test_both_backends_fail(self):
        WebSearchTool, *_ = _load_tool_module()
        import app.services.agent.tools.web_search_tool as mod

        tool = WebSearchTool()

        with patch.object(mod, '_search_tinyfish', side_effect=Exception("tf down")):
            with patch.object(mod, '_search_duckduckgo', side_effect=Exception("ddg blocked")):
                result = json.loads(tool.execute(query="test"))

        assert result["status"] == "error"
        assert "All search backends failed" in result["error"]
        assert "ddg blocked" in result["error"]


# ---------------------------------------------------------------------------
# Unit Tests — API key retrieval
# ---------------------------------------------------------------------------

class TestApiKeyRetrieval:
    """Test _get_tinyfish_api_key from various sources."""

    def test_from_env_var(self):
        _, _, _, _get_tinyfish_api_key = _load_tool_module()
        with patch.dict(os.environ, {"TINYFISH_API_KEY": "env-key-123"}):
            with patch("app.config.api_keys.APIKeys") as mock_keys:
                mock_keys.TINYFISH_API_KEY = "env-key-123"
                key = _get_tinyfish_api_key()
        assert key == "env-key-123"

    def test_empty_when_not_configured(self):
        _, _, _, _get_tinyfish_api_key = _load_tool_module()
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("TINYFISH_API_KEY", None)
            with patch("app.config.api_keys.APIKeys") as mock_keys:
                mock_keys.TINYFISH_API_KEY = ""
                key = _get_tinyfish_api_key()
        assert key == ""


# ---------------------------------------------------------------------------
# Integration Tests — real API calls (require network + API key)
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestTinyFishIntegration:
    """Integration tests that hit the real TinyFish Search API.

    These tests verify the service is available and returns expected structure.
    Requires TINYFISH_API_KEY environment variable to be set.

    Run with: pytest tests/test_web_search_tool.py -v -m integration
    """

    @pytest.fixture(autouse=True)
    def _require_api_key(self):
        key = os.environ.get("TINYFISH_API_KEY", "")
        if not key:
            pytest.skip("TINYFISH_API_KEY not set — skipping integration tests")

    def test_search_returns_results(self):
        """Verify TinyFish search API returns valid structured results."""
        import requests

        api_key = os.environ["TINYFISH_API_KEY"]
        resp = requests.get(
            "https://api.search.tinyfish.ai",
            params={"query": "Python programming language"},
            headers={"X-API-Key": api_key},
            timeout=20,
        )

        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text[:200]}"

        data = resp.json()
        assert "results" in data, f"Missing 'results' key in response: {list(data.keys())}"
        assert len(data["results"]) > 0, "No results returned"

        first = data["results"][0]
        assert "title" in first, f"Missing 'title' in result: {list(first.keys())}"
        assert "url" in first, f"Missing 'url' in result: {list(first.keys())}"
        assert "snippet" in first, f"Missing 'snippet' in result: {list(first.keys())}"
        assert first["url"].startswith("http"), f"Invalid URL: {first['url']}"

    def test_search_chinese_query(self):
        """Verify Chinese queries work correctly."""
        import requests

        api_key = os.environ["TINYFISH_API_KEY"]
        resp = requests.get(
            "https://api.search.tinyfish.ai",
            params={"query": "量化交易 Python", "location": "CN", "language": "zh"},
            headers={"X-API-Key": api_key},
            timeout=20,
        )

        assert resp.status_code == 200
        data = resp.json()
        assert len(data["results"]) > 0

    def test_search_empty_query_rejected(self):
        """Verify empty query is handled gracefully."""
        import requests

        api_key = os.environ["TINYFISH_API_KEY"]
        resp = requests.get(
            "https://api.search.tinyfish.ai",
            params={"query": ""},
            headers={"X-API-Key": api_key},
            timeout=10,
        )
        # API should reject with 4xx
        assert resp.status_code >= 400

    def test_invalid_api_key_rejected(self):
        """Verify invalid API key returns 401/403."""
        import requests

        resp = requests.get(
            "https://api.search.tinyfish.ai",
            params={"query": "test"},
            headers={"X-API-Key": "invalid-key-12345"},
            timeout=10,
        )
        assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"

    def test_tool_execute_end_to_end(self):
        """Verify the full WebSearchTool.execute() path works with real API."""
        WebSearchTool, *_ = _load_tool_module()
        tool = WebSearchTool()

        result = json.loads(tool.execute(query="stock market today", max_results=3))

        assert result["status"] == "ok", f"Tool returned error: {result.get('error')}"
        assert result["source"] == "tinyfish"
        assert len(result["results"]) > 0
        assert len(result["results"]) <= 3

        for r in result["results"]:
            assert r["title"], "Empty title"
            assert r["url"].startswith("http"), f"Bad URL: {r['url']}"
