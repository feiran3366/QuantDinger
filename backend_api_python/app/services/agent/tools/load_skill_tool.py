"""Load skill tool: load full skill documentation by name.

Adapted from Vibe-Trading ``agent/src/tools/load_skill_tool.py``.
Uses the Axi Quant SkillsLoader instead of the Vibe-Trading one.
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

from app.services.agent.skills import SkillsLoader


class LoadSkillTool(BaseTool):
    """Load the full documentation for a named skill."""

    name = "load_skill"
    description = "Load full documentation for a named skill. Use this to learn about unfamiliar strategy patterns or workflows before starting."
    parameters = {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": "Skill name (e.g. 'strategy-generate', 'momentum')",
            },
        },
        "required": ["name"],
    }
    repeatable = True

    def __init__(self, skills_loader: SkillsLoader | None = None) -> None:
        """Initialize LoadSkillTool.

        Args:
            skills_loader: SkillsLoader instance; creates one automatically if omitted.
        """
        self._loader = skills_loader or SkillsLoader()

    def execute(self, **kwargs: Any) -> str:
        """Load skill documentation.

        Args:
            **kwargs: Must include name.

        Returns:
            Full skill documentation or an error message.
        """
        name = kwargs["name"]
        content = self._loader.get_content(name)
        return json.dumps({
            "status": "ok" if not content.startswith("Error:") else "error",
            "content": content,
        }, ensure_ascii=False)