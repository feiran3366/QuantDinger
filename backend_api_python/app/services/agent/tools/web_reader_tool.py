"""Web reader tool: TinyFish Fetch (primary) with Jina Reader fallback.

Primary: TinyFish Fetch API (https://api.fetch.tinyfish.ai)
  - Renders pages in a real browser, extracts clean markdown
  - Requires API key (X-API-Key header)
Fallback: Jina Reader API (https://r.jina.ai/)
  - Free, no API key required
"""

from __future__ import annotations

import ipaddress
import json
import logging
from typing import Any
from urllib.parse import urlsplit

import requests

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

TINYFISH_FETCH_URL = "https://api.fetch.tinyfish.ai"
_JINA_PREFIX = "https://r.jina.ai/"
_TIMEOUT = 30
_MAX_LENGTH = 8000
_CACHED_MARKER = "Warning: This is a cached snapshot"


def _get_tinyfish_api_key() -> str:
    """Retrieve TinyFish API key from config."""
    try:
        from app.config.api_keys import APIKeys
        return APIKeys.TINYFISH_API_KEY or ""
    except Exception:
        import os
        return os.getenv("TINYFISH_API_KEY", "")


def _url_allowed(url: str) -> tuple[bool, str]:
    """Return whether a URL is safe to forward to a remote reader service."""
    try:
        parsed = urlsplit(url.strip())
    except ValueError:
        return False, "target URL is not allowed"

    if parsed.scheme.lower() not in {"http", "https"}:
        return False, "target URL is not allowed"
    if not parsed.hostname:
        return False, "target URL is not allowed"
    if parsed.username or parsed.password:
        return False, "target URL is not allowed"

    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost") or host.endswith(".local"):
        return False, "target URL is not allowed"

    ip_host = host.split("%", 1)[0]
    try:
        ip = ipaddress.ip_address(ip_host)
    except ValueError:
        return True, ""

    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or not ip.is_global
    ):
        return False, "target URL is not allowed"
    return True, ""


def _fetch_tinyfish(url: str) -> dict:
    """Fetch URL content via TinyFish Fetch API. Raises on failure."""
    api_key = _get_tinyfish_api_key()
    if not api_key:
        raise ValueError("TinyFish API key not configured")

    resp = requests.post(
        TINYFISH_FETCH_URL,
        json={"urls": [url], "format": "markdown"},
        headers={
            "X-API-Key": api_key,
            "Content-Type": "application/json",
        },
        timeout=_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()

    results = data.get("results", [])
    errors = data.get("errors", [])

    if errors and not results:
        err = errors[0]
        raise RuntimeError(f"TinyFish fetch error: {err.get('error', 'unknown')}")

    if not results:
        raise RuntimeError("TinyFish returned empty results")

    item = results[0]
    text = item.get("text", "") or ""
    title = item.get("title", "") or ""

    if len(text) > _MAX_LENGTH:
        text = text[:_MAX_LENGTH] + f"\n\n... (truncated, total {len(item.get('text', ''))} chars)"

    return {
        "status": "ok",
        "title": title,
        "url": item.get("final_url") or url,
        "content": text,
        "length": len(item.get("text", "") or ""),
        "source": "tinyfish",
    }


def _fetch_jina(url: str, no_cache: bool = False) -> dict:
    """Fetch URL content via Jina Reader API (fallback)."""
    headers = {"Accept": "text/markdown"}
    if no_cache:
        headers["x-no-cache"] = "true"

    resp = requests.get(
        f"{_JINA_PREFIX}{url}",
        headers=headers,
        timeout=_TIMEOUT,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Jina Reader HTTP {resp.status_code}: {resp.text[:300]}")

    text = resp.text
    title = ""
    for line in text.split("\n"):
        if line.startswith("Title:"):
            title = line[6:].strip()
            break

    full_length = len(text)
    if len(text) > _MAX_LENGTH:
        text = text[:_MAX_LENGTH] + f"\n\n... (truncated, total {full_length} chars)"

    result = {
        "status": "ok",
        "title": title,
        "url": url,
        "content": text,
        "length": full_length,
        "source": "jina",
    }
    if _CACHED_MARKER in resp.text:
        result["cached"] = True
    return result


def read_url(url: str, no_cache: bool = False) -> str:
    """Fetch web page content. TinyFish primary, Jina Reader fallback.

    Args:
        url: Target URL.
        no_cache: When true, ask for a fresh (uncached) fetch.

    Returns:
        JSON result with title, content, url, source.
    """
    target_url = url.strip()
    allowed, error = _url_allowed(target_url)
    if not allowed:
        return json.dumps({"status": "error", "error": error}, ensure_ascii=False)

    # Primary: TinyFish Fetch
    try:
        result = _fetch_tinyfish(target_url)
        return json.dumps(result, ensure_ascii=False)
    except Exception as exc:
        logger.info("TinyFish Fetch unavailable (%s), trying Jina fallback", exc)

    # Fallback: Jina Reader
    try:
        result = _fetch_jina(target_url, no_cache=no_cache)
        return json.dumps(result, ensure_ascii=False)
    except requests.Timeout:
        return json.dumps({"status": "error", "error": f"Request timed out ({_TIMEOUT}s)"}, ensure_ascii=False)
    except Exception as exc:
        logger.warning("All fetch backends failed: %s", exc)
        return json.dumps(
            {"status": "error", "error": f"All fetch backends failed: {exc}"},
            ensure_ascii=False,
        )


class WebReaderTool(BaseTool):
    """Fetch web pages as Markdown via TinyFish (primary) or Jina Reader (fallback)."""

    name = "read_url"
    description = (
        "Fetch web page content: provide a URL and receive the page as clean Markdown text. "
        "Useful for reading docs, articles, API references, etc."
    )
    parameters = {
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "URL of the web page to read"},
            "no_cache": {"type": "boolean", "description": "Request a fresh (uncached) fetch", "default": False},
        },
        "required": ["url"],
    }
    repeatable = True

    def execute(self, **kwargs: Any) -> str:
        return read_url(kwargs["url"], no_cache=bool(kwargs.get("no_cache", False)))
