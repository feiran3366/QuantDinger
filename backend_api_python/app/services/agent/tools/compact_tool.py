"""Compact tool: model-initiated context compression.

Copied from Vibe-Trading ``agent/src/tools/compact_tool.py``.
No Vibe-Trading-specific dependencies needed.
"""

from __future__ import annotations

import json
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


class CompactTool(BaseTool):
    """Compress conversation history to free context space."""

    name = "compact"
    description = "Compress conversation history to free context space. Call when the conversation feels long or you're losing track of earlier context. Optionally specify focus_topic to preserve details about a specific subject."
    parameters = {
        "type": "object",
        "properties": {
            "focus_topic": {
                "type": "string",
                "description": "Topic to preserve in detail during compression (e.g. 'AAPL backtest')",
            },
        },
        "required": [],
    }
    is_readonly = False

    def execute(self, **kwargs: Any) -> str:
        """Trigger context compression.

        The actual compression is handled by the agent loop; this tool
        simply signals intent and returns a confirmation.

        Args:
            **kwargs: Optionally focus_topic.

        Returns:
            JSON string confirming compression was triggered.
        """
        focus_topic = kwargs.get("focus_topic", "")
        if focus_topic:
            return json.dumps({"status": "ok", "message": f"Compression triggered with focus on: {focus_topic}"})
        return json.dumps({"status": "ok", "message": "Compression triggered"})