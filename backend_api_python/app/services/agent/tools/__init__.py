"""Build tool registry for Axi Quant Agent -- 10 core tools.

The sub-package ``app.services.agent.tools`` contains individual tool
implementations.  ``BaseTool`` and ``ToolRegistry`` live in the parent-level
``app.services.agent.tools`` module (``tools.py``), NOT in this sub-package.

Because the sub-package's ``__init__.py`` shadows the parent ``tools.py``
module, we use ``importlib`` to load the parent module by file path and
extract ``BaseTool`` and ``ToolRegistry`` from it.  The individual tool
files use the same technique.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

# Load the parent-level tools.py module by file path, bypassing the
# sub-package shadowing that makes ``import app.services.agent.tools``
# resolve to this __init__.py instead of tools.py.
_parent_mod_path = Path(__file__).resolve().parent.parent / "tools.py"
_spec = importlib.util.spec_from_file_location("_axiquant_agent_tools_base", str(_parent_mod_path))
_parent_mod = importlib.util.module_from_spec(_spec)
sys.modules["_axiquant_agent_tools_base"] = _parent_mod
_spec.loader.exec_module(_parent_mod)

BaseTool = _parent_mod.BaseTool
ToolRegistry = _parent_mod.ToolRegistry

from app.services.agent.tools.backtest_tool import BacktestTool
from app.services.agent.tools.indicator_tool import IndicatorTool
from app.services.agent.tools.strategy_tool import StrategyTool
from app.services.agent.tools.market_data_tool import MarketDataTool
from app.services.agent.tools.web_search_tool import WebSearchTool
from app.services.agent.tools.web_reader_tool import WebReaderTool
from app.services.agent.tools.file_tool import FileTool
from app.services.agent.tools.compact_tool import CompactTool
from app.services.agent.tools.load_skill_tool import LoadSkillTool
from app.services.agent.tools.remember_tool import RememberTool

# Re-export BaseTool / ToolRegistry so sub-package users can import from here
# without reaching into the parent module.
__all__ = [
    "BaseTool",
    "ToolRegistry",
    "BacktestTool",
    "IndicatorTool",
    "StrategyTool",
    "MarketDataTool",
    "WebSearchTool",
    "WebReaderTool",
    "FileTool",
    "CompactTool",
    "LoadSkillTool",
    "RememberTool",
    "build_registry",
]


def build_registry() -> ToolRegistry:
    """Build and return a ToolRegistry with all available core tools.

    Only tools whose ``check_available()`` returns True are registered.
    """
    registry = ToolRegistry()
    tool_classes = [
        BacktestTool,
        IndicatorTool,
        StrategyTool,
        MarketDataTool,
        WebSearchTool,
        WebReaderTool,
        FileTool,
        CompactTool,
        LoadSkillTool,
        RememberTool,
    ]
    for tool_cls in tool_classes:
        tool_instance = tool_cls()
        if tool_instance.check_available():
            registry.register(tool_instance)
    return registry