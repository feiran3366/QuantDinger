"""Web search tool: TinyFish Search (primary) with DuckDuckGo fallback.

Primary: TinyFish Search API (https://api.search.tinyfish.ai)
  - Requires API key (X-API-Key header), configured in system settings
  - Returns structured results with title, snippet, URL
Fallback: DuckDuckGo via ddgs/duckduckgo_search package
  - Activates when TinyFish is unavailable or API key not configured
"""

from __future__ import annotations

import json
import logging
from typing import Any

import importlib.util
import sys
from pathlib import Path

_parent_mod_path = Path(__file__).resolve().parent.parent / "tools.py"
_spec = importlib.util.spec_from_file_location("_axiquant_agent_tools_base", str(_parent_mod_path))
_parent_mod = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("_axiquant_agent_tools_base", _parent_mod)
_spec.loader.exec_module(_parent_mod)
BaseTool = _parent_mod.BaseTool

logger = logging.getLogger(__name__)

TINYFISH_SEARCH_URL = "https://api.search.tinyfish.ai"


def _get_tinyfish_api_key() -> str:
    """Retrieve TinyFish API key from config."""
    try:
        from app.config.api_keys import APIKeys
        return APIKeys.TINYFISH_API_KEY or ""
    except Exception:
        import os
        return os.getenv("TINYFISH_API_KEY", "")


def _search_tinyfish(query: str, max_results: int) -> list[dict]:
    """Call TinyFish Search API. Raises on failure."""
    import requests

    api_key = _get_tinyfish_api_key()
    if not api_key:
        raise ValueError("TinyFish API key not configured")

    resp = requests.get(
        TINYFISH_SEARCH_URL,
        params={"query": query},
        headers={"X-API-Key": api_key},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    results = []
    for r in data.get("results", [])[:max_results]:
        results.append({
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "snippet": r.get("snippet", ""),
        })
    return results


def _search_duckduckgo(query: str, max_results: int) -> list[dict]:
    """Call DuckDuckGo via ddgs package. Raises on failure."""
    try:
        from ddgs import DDGS
    except ImportError:
        from duckduckgo_search import DDGS

    with DDGS() as ddgs:
        raw = list(ddgs.text(query, max_results=max_results))

    return [
        {
            "title": r.get("title", ""),
            "url": r.get("href", ""),
            "snippet": r.get("body", ""),
        }
        for r in raw
    ]


class WebSearchTool(BaseTool):
    """Search the web via TinyFish (primary) or DuckDuckGo (fallback)."""

    name = "web_search"

    @classmethod
    def check_available(cls) -> bool:
        """Available if requests or ddgs/duckduckgo_search is installed."""
        for mod in ("requests", "httpx", "ddgs", "duckduckgo_search"):
            try:
                __import__(mod)
                return True
            except ImportError:
                continue
        return False

    description = (
        "Search the web and return top results with title, URL, and snippet. "
        "Use this to find information, news, or URLs before reading them with read_url."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results to return (default 5, max 10)",
                "default": 5,
            },
        },
        "required": ["query"],
    }
    repeatable = True

    def execute(self, **kwargs: Any) -> str:
        """Run web search with automatic fallback.

        Tries TinyFish Search first; falls back to DuckDuckGo on any failure.
        """
        query = kwargs["query"]
        max_results = min(int(kwargs.get("max_results", 5)), 10)

        results = None
        source = None

        # Primary: TinyFish Search
        try:
            results = _search_tinyfish(query, max_results)
            source = "tinyfish"
        except Exception as exc:
            logger.info("TinyFish Search unavailable (%s), trying DuckDuckGo fallback", exc)

        # Fallback: DuckDuckGo
        if results is None:
            try:
                results = _search_duckduckgo(query, max_results)
                source = "duckduckgo"
            except Exception as exc:
                logger.warning("All search backends failed. Last error: %s", exc)
                return json.dumps(
                    {"status": "error", "error": f"All search backends failed: {exc}"},
                    ensure_ascii=False,
                )

        payload = {"status": "ok", "query": query, "source": source, "results": results}
        return json.dumps(payload, ensure_ascii=False)
