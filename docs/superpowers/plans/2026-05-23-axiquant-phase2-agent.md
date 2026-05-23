# Phase 2: Agent Module Embedding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Embed Vibe-Trading Agent core into Flask backend as `app/services/agent/` sub-package, slimmed for Axi Quant (A-stock/HK/US focus). Users can chat with Agent via Flask SSE API.

**Architecture:** Agent core is framework-agnostic (zero FastAPI refs). Embed by copying slimmed source into Flask service layer. Agent tools call Flask service functions directly (no HTTP). SSE streaming via Flask `stream_with_context`.

**Tech Stack:** Flask 3, langchain-openai, pydantic, DuckDB, SQLite FTS5 (optional), akshare/yfinance/mootdx

**Prerequisite:** Phase 1A + 1B complete on branch `feat/phase1a-duckdb-migration`.

---

## Task 1: Create Agent Sub-Package Skeleton + Copy Core Modules

**Files:**
- Create: `backend_api_python/app/services/agent/__init__.py`
- Create: `backend_api_python/app/services/agent/loop.py` (from Vibe-Trading `agent/src/agent/loop.py`)
- Create: `backend_api_python/app/services/agent/tools.py` (from Vibe-Trading `agent/src/agent/tools.py`)
- Create: `backend_api_python/app/services/agent/context.py` (from Vibe-Trading `agent/src/agent/context.py`)
- Create: `backend_api_python/app/services/agent/skills.py` (from Vibe-Trading `agent/src/agent/skills.py`)
- Create: `backend_api_python/app/services/agent/trace.py` (from Vibe-Trading `agent/src/agent/trace.py`)
- Create: `backend_api_python/app/services/agent/progress.py` (from Vibe-Trading `agent/src/agent/progress.py`)
- Create: `backend_api_python/app/services/agent/frontmatter.py` (from Vibe-Trading `agent/src/agent/frontmatter.py`)
- Create: `backend_api_python/app/services/agent/config.py` (from Vibe-Trading `agent/src/config/schema.py` + `loader.py`)
- Create: `backend_api_python/app/services/agent/memory.py` (from Vibe-Trading `agent/src/agent/memory.py`)
- Create: `backend_api_python/app/services/agent/session.py` (NEW — DuckDB session management)

- [ ] **Step 1: Create directory structure**

```bash
mkdir -p backend_api_python/app/services/agent
```

- [ ] **Step 2: Copy core modules from Vibe-Trading, adapting imports**

Copy each file from `/Users/ericlee/workspace/Vibe-Trading/agent/src/agent/` and `/Users/ericlee/workspace/Vibe-Trading/agent/src/config/` and `/Users/ericlee/workspace/Vibe-Trading/agent/src/memory/` into `backend_api_python/app/services/agent/`.

For each copied file, change import paths:
- `from src.agent.xxx` → `from app.services.agent.xxx`
- `from src.providers.xxx` → `from app.services.agent.providers.xxx`
- `from src.tools.xxx` → `from app.services.agent.tools.xxx`
- `from src.memory.xxx` → `from app.services.agent.memory.xxx`
- `from src.config.xxx` → `from app.services.agent.config.xxx`
- `from src.core.xxx` → `from app.services.agent.core.xxx`
- Remove any `from src.api.xxx` imports (not needed)

Key slimming changes in `loop.py`:
- Remove `_bash_call_count` guard (bash tool won't be registered)
- Remove swarm/preset references if any
- Keep the 5-layer compression intact
- Change `RUNS_DIR` to use Axi Quant data directory

Key slimming changes in `tools.py` (ToolRegistry):
- Keep BaseTool and ToolRegistry exactly as-is
- No code changes needed

Key slimming changes in `context.py` (ContextBuilder):
- Replace system prompt template: "Vibe-Trading" → "Axi Quant", remove crypto references
- Keep Progressive Skill disclosure mechanism intact
- Change memory_dir default to Axi Quant data directory

Key slimming changes in `skills.py` (SkillsLoader):
- Keep Skill and SkillsLoader as-is
- Change default `skills_dir` to `app/services/agent/skills/`

- [ ] **Step 3: Create __init__.py**

```python
"""Axi Quant Agent module — Vibe-Trading Agent core slimmed and embedded."""
```

- [ ] **Step 4: Create session.py — DuckDB session management**

```python
"""Agent session management — stores sessions and messages in DuckDB."""
import json
from datetime import datetime
from app.utils.db_duckdb import DuckDBManager


def create_session(user_id: int = 1, title: str = "") -> dict:
    """Create a new agent session."""
    DuckDBManager.execute_insert(
        "INSERT INTO qd_agent_session (user_id, title, model_provider, model_name, created_at) VALUES (?, ?, ?, ?, ?)",
        [user_id, title, "", "", datetime.utcnow().isoformat()]
    )
    row = DuckDBManager.execute_one("SELECT LAST val FROM qd_config WHERE key = 'last_agent_session'")
    # Return session info
    ...

def list_sessions(user_id: int = 1) -> list:
    """List all sessions for a user."""
    ...

def save_message(session_id: int, role: str, content: str) -> None:
    """Save a message to DuckDB."""
    ...

def get_session_messages(session_id: int) -> list:
    """Get all messages for a session."""
    ...
```

- [ ] **Step 5: Add DuckDB tables for agent sessions**

Add to `db_duckdb.py` init_schema():
```sql
CREATE TABLE IF NOT EXISTS qd_agent_session (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL DEFAULT 1,
    title           VARCHAR NOT NULL DEFAULT '',
    model_provider  VARCHAR DEFAULT '',
    model_name      VARCHAR DEFAULT '',
    system_prompt   VARCHAR DEFAULT '',
    summary         VARCHAR DEFAULT '',
    created_at      TIMESTAMP DEFAULT current_timestamp,
    updated_at      TIMESTAMP DEFAULT current_timestamp
);

CREATE TABLE IF NOT EXISTS qd_agent_message (
    id              INTEGER PRIMARY KEY,
    session_id      INTEGER NOT NULL,
    role            VARCHAR NOT NULL,  -- 'user', 'assistant', 'tool'
    content         VARCHAR,
    tool_name       VARCHAR DEFAULT '',
    tool_call_id    VARCHAR DEFAULT '',
    reasoning       VARCHAR DEFAULT '',
    token_count     INTEGER DEFAULT 0,
    created_at      TIMESTAMP DEFAULT current_timestamp
);
```

- [ ] **Step 6: Verify agent module imports work**

```bash
cd backend_api_python && source .venv/bin/activate
python -c "from app.services.agent.tools import ToolRegistry, BaseTool; print('ToolRegistry imported OK')"
python -c "from app.services.agent.loop import AgentLoop; print('AgentLoop imported OK')"
```

- [ ] **Step 7: Run tests**

```bash
pytest tests/ -v
```

- [ ] **Step 8: Commit**

```bash
git add -A backend_api_python/
git commit -m "feat: create agent sub-package skeleton with core modules from Vibe-Trading"
```

---

## Task 2: Copy and Slim LLM Providers + Memory System

**Files:**
- Create: `backend_api_python/app/services/agent/providers/__init__.py`
- Create: `backend_api_python/app/services/agent/providers/base.py` (NEW — abstract base)
- Create: `backend_api_python/app/services/agent/providers/openai.py` (from Vibe-Trading, slimmed)
- Create: `backend_api_python/app/services/agent/providers/deepseek.py` (from Vibe-Trading)
- Create: `backend_api_python/app/services/agent/providers/qwen.py` (from Vibe-Trading)
- Create: `backend_api_python/app/services/agent/providers/ollama.py` (from Vibe-Trading)
- Create: `backend_api_python/app/services/agent/providers/chat.py` (from Vibe-Trading `providers/chat.py`)
- Create: `backend_api_python/app/services/agent/providers/llm.py` (from Vibe-Trading `providers/llm.py`)
- Create: `backend_api_python/app/services/agent/persistent_memory.py` (from Vibe-Trading `memory/persistent.py`)
- Modify: `backend_api_python/requirements.txt` — add langchain-openai, pydantic

- [ ] **Step 1: Create providers directory and copy files**

```bash
mkdir -p backend_api_python/app/services/agent/providers
```

Copy `chat.py` and `llm.py` from Vibe-Trading `agent/src/providers/`. Adapt imports:
- `from src.providers.xxx` → `from app.services.agent.providers.xxx`

- [ ] **Step 2: Slim llm.py — keep only 4 providers**

In `llm.py`, the `build_llm()` function has a provider map with 13 entries. Slim to keep only:
- OpenAI (default)
- DeepSeek
- DashScope/Qwen
- Ollama

Remove entries for: OpenRouter, Gemini, Groq, Zhipu, Moonshot, MiniMax, Mimo, ZAI, OpenAI-Codex.

- [ ] **Step 3: Slim chat.py — remove Codex special path**

In `chat.py`, `ChatLLM` may reference `OpenAI_codex` provider. Remove this branch. Keep `ChatOpenAIWithReasoning` subclass intact (needed for DeepSeek/Qwen reasoning models).

- [ ] **Step 4: Copy persistent_memory.py**

Copy `agent/src/memory/persistent.py` to `app/services/agent/persistent_memory.py`. Adapt imports:
- `from src.agent.frontmatter` → `from app.services.agent.frontmatter`
- Change default `memory_dir` from `~/.vibe-trading/memory/` to use `app.utils.paths.get_data_dir()` + `/agent/memory/`

- [ ] **Step 5: Add dependencies to requirements.txt**

Add:
```
langchain-openai>=0.1.0
pydantic>=2.0
```

- [ ] **Step 6: Verify imports**

```bash
source .venv/bin/activate
pip install -r requirements.txt
python -c "from app.services.agent.providers.chat import ChatLLM; print('ChatLLM imported OK')"
python -c "from app.services.agent.persistent_memory import PersistentMemory; print('PersistentMemory imported OK')"
```

- [ ] **Step 7: Run tests**

```bash
pytest tests/ -v
```

- [ ] **Step 8: Commit**

```bash
git add -A backend_api_python/
git commit -m "feat: add LLM providers (OpenAI/DeepSeek/Qwen/Ollama) and persistent memory from Vibe-Trading"
```

---

## Task 3: Copy and Slim Agent Tools (8 core tools)

**Files:**
- Create: `backend_api_python/app/services/agent/tools/__init__.py` (slimmed registry)
- Create: `backend_api_python/app/services/agent/tools/backtest_tool.py`
- Create: `backend_api_python/app/services/agent/tools/indicator_tool.py` (NEW — bridges to Flask service)
- Create: `backend_api_python/app/services/agent/tools/strategy_tool.py` (NEW — bridges to Flask service)
- Create: `backend_api_python/app/services/agent/tools/market_data_tool.py` (NEW — bridges to data sources)
- Create: `backend_api_python/app/services/agent/tools/web_search_tool.py` (from Vibe-Trading)
- Create: `backend_api_python/app/services/agent/tools/web_reader_tool.py` (from Vibe-Trading)
- Create: `backend_api_python/app/services/agent/tools/file_tool.py` (from Vibe-Trading `read_file_tool.py` + `write_file_tool.py`)
- Create: `backend_api_python/app/services/agent/tools/compact_tool.py` (from Vibe-Trading)
- Create: `backend_api_python/app/services/agent/tools/load_skill_tool.py` (from Vibe-Trading)
- Create: `backend_api_python/app/services/agent/tools/remember_tool.py` (from Vibe-Trading)

- [ ] **Step 1: Create tools directory**

```bash
mkdir -p backend_api_python/app/services/agent/tools
```

- [ ] **Step 2: Copy and adapt web_search, web_reader, compact, load_skill, remember tools**

Copy these 5 tools from Vibe-Trading `agent/src/tools/`. For each:
- Adapt import paths (`from src.xxx` → `from app.services.agent.xxx`)
- Remove any crypto/alpha_zoo/bash references
- `web_search_tool.py`: keep DuckDuckGo search, add `ddgs` dependency
- `web_reader_tool.py`: keep Jina Reader API approach, add `httpx` (already in requirements)
- `compact_tool.py`: keep as-is (triggers context compression)
- `load_skill_tool.py`: keep as-is (loads skill markdown on demand)
- `remember_tool.py`: keep as-is (persistent memory CRUD)

- [ ] **Step 3: Create backtest_tool.py**

Bridge to Flask backtest service:
```python
class BacktestTool(BaseTool):
    name = "backtest"
    description = "运行回测分析，获取回测结果和绩效统计"
    parameters = {
        "action": {"type": "string", "enum": ["run", "list", "detail"]},
        "strategy_id": {"type": "string"},
        "symbol": {"type": "string"},
        "start_date": {"type": "string"},
        "end_date": {"type": "string"},
    }
    def execute(self, **kwargs):
        from app.services.backtest import run_backtest, get_backtest_result
        ...
```

- [ ] **Step 4: Create indicator_tool.py**

Bridge to Flask indicator service:
```python
class IndicatorTool(BaseTool):
    name = "indicator"
    description = "创建、编辑、回测量化指标"
    parameters = {
        "action": {"type": "string", "enum": ["create", "edit", "backtest", "list"]},
        "code": {"type": "string"},
        "name": {"type": "string"},
        "indicator_id": {"type": "string"},
    }
    def execute(self, **kwargs):
        from app.services.indicator import create_indicator_code, run_indicator_backtest
        ...
```

- [ ] **Step 5: Create strategy_tool.py**

Bridge to Flask strategy service (will connect to sim trading in Phase 3):
```python
class StrategyTool(BaseTool):
    name = "strategy"
    description = "创建模拟策略、查看策略状态、启动停止监控"
    parameters = {
        "action": {"type": "string", "enum": ["create", "status", "start", "stop", "list"]},
        "strategy_id": {"type": "string"},
        "indicator_id": {"type": "string"},
        "symbol": {"type": "string"},
    }
    def execute(self, **kwargs):
        from app.services.strategy import create_strategy, get_strategy_detail
        ...
```

- [ ] **Step 6: Create market_data_tool.py**

Bridge to data sources:
```python
class MarketDataTool(BaseTool):
    name = "market_data"
    description = "获取A股、港股、美股行情数据"
    parameters = {
        "action": {"type": "string", "enum": ["kline", "ticker", "quote"]},
        "symbol": {"type": "string"},
        "market": {"type": "string", "enum": ["a_share", "hk", "us"]},
        "period": {"type": "string"},
    }
    def execute(self, **kwargs):
        from app.services.agent.data_sources import get_data_loader
        ...
```

- [ ] **Step 7: Create file_tool.py**

Combine read/write file capabilities for broker statement imports etc:
```python
class FileTool(BaseTool):
    name = "file"
    description = "读写文件（导入交割单、读取财报等）"
    parameters = {
        "action": {"type": "string", "enum": ["read", "write", "list", "import"]},
        "path": {"type": "string"},
        "content": {"type": "string"},
    }
    def execute(self, **kwargs):
        ...
```

- [ ] **Step 8: Create slimmed tools/__init__.py registry builder**

```python
"""Build tool registry for Axi Quant Agent — 8 core tools."""
from app.services.agent.tools.base import BaseTool, ToolRegistry
from app.services.agent.tools.backtest_tool import BacktestTool
from app.services.agent.tools.indicator_tool import IndicatorTool
from app.services.agent.tools.strategy_tool import StrategyTool
from app.services.agent.tools.market_data_tool import MarketDataTool
from app.services.agent.tools.web_search_tool import WebSearchTool
from app.services.agent.tools.web_reader_tool import WebReaderTool
from app.services.agent.tools.file_tool import FileTool
from app.services.agent.tools.compact_tool import CompactTool

def build_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for tool_cls in [
        BacktestTool, IndicatorTool, StrategyTool, MarketDataTool,
        WebSearchTool, WebReaderTool, FileTool, CompactTool,
    ]:
        if tool_cls.check_available():
            registry.register(tool_cls())
    return registry
```

- [ ] **Step 9: Add ddgs dependency**

Add to requirements.txt:
```
duckduckgo-search>=4.0
```

- [ ] **Step 10: Run tests**

```bash
pytest tests/ -v
```

- [ ] **Step 11: Commit**

```bash
git add -A backend_api_python/
git commit -m "feat: add 8 core agent tools (backtest, indicator, strategy, market_data, web_search, web_reader, file, compact)"
```

---

## Task 4: Copy and Slim Skills (~20 financial skills)

**Files:**
- Create: `backend_api_python/app/services/agent/skills/` directory with ~20 markdown skill files
- Copy from Vibe-Trading `agent/src/skills/`: akshare, chanlun, candlestick, ichimoku, smc, technical-basic, financial-statement, valuation-model, earnings-forecast, dividend-analysis, macro-analysis, sector-rotation, geopolitical-risk, strategy-generate, trade-journal, behavioral-finance, backtest-diagnose, a-share-screening (if exists), yfinance-data (if exists)
- Create: NEW skills for A-share-fundamental, hk-stock-analysis, us-stock-analysis, mootdx-data

- [ ] **Step 1: Create skills directory structure**

```bash
mkdir -p backend_api_python/app/services/agent/skills/a-share
mkdir -p backend_api_python/app/services/agent/skills/hk-us
mkdir -p backend_api_python/app/services/agent/skills/technical
mkdir -p backend_api_python/app/services/agent/skills/fundamental
mkdir -p backend_api_python/app/services/agent/skills/macro
mkdir -p backend_api_python/app/services/agent/skills/indicator-gen
mkdir -p backend_api_python/app/services/agent/skills/trade-journal
mkdir -p backend_api_python/app/services/agent/skills/backtest
```

- [ ] **Step 2: Copy applicable skills from Vibe-Trading**

```bash
VT=/Users/ericlee/workspace/Vibe-Trading/agent/src/skills
AQ=/Users/ericlee/workspace/QuantDinger/backend_api_python/app/services/agent/skills

# Copy matching skills
cp $VT/akshare/SKILL.md $AQ/a-share/akshare-data.md
cp $VT/chanlun/SKILL.md $AQ/technical/chanlun.md
cp $VT/candlestick/SKILL.md $AQ/technical/candlestick.md
cp $VT/ichimoku/SKILL.md $AQ/technical/ichimoku.md   # if exists
cp $VT/smc/SKILL.md $AQ/technical/smc.md              # if exists
cp $VT/technical-basic/SKILL.md $AQ/technical/technical-basic.md  # if exists
cp $VT/financial-statement/SKILL.md $AQ/fundamental/financial-statement.md
cp $VT/valuation-model/SKILL.md $AQ/fundamental/valuation-model.md  # if exists
cp $VT/dividend-analysis/SKILL.md $AQ/fundamental/dividend-analysis.md
cp $VT/macro-analysis/SKILL.md $AQ/macro/macro-analysis.md  # if exists
cp $VT/sector-rotation/SKILL.md $AQ/macro/sector-rotation.md  # if exists
cp $VT/strategy-generate/SKILL.md $AQ/indicator-gen/strategy-generate.md  # if exists
cp $VT/trade-journal/SKILL.md $AQ/trade-journal/trade-journal.md
cp $VT/behavioral-finance/SKILL.md $AQ/trade-journal/behavioral-bias.md
cp $VT/backtest-diagnose/SKILL.md $AQ/backtest/backtest-diagnose.md  # if exists
```

Note: Some skills may not exist in Vibe-Trading with these exact names. Use `ls` to check actual names and adjust accordingly. Skills that don't exist will need to be created as new minimal stubs.

- [ ] **Step 3: Create new skills for markets not covered by Vibe-Trading**

For skills not in Vibe-Trading (hk-stock-analysis, us-stock-analysis, mootdx-data, a-share-screening, a-share-fundamental), create minimal SKILL.md files with:
- Frontmatter (name, description, category)
- One-line skill description
- Brief instructions for the Agent on how to use relevant data sources

- [ ] **Step 4: Adapt skill content — replace Vibe-Trading references with Axi Quant**

In each copied skill file:
- Replace "Vibe-Trading" → "Axi Quant"
- Replace crypto exchange references with A-stock/HK/US equivalents
- Remove any ccxt/crypto-specific instructions
- Ensure skill categories match the directory structure

- [ ] **Step 5: Verify skills load correctly**

```bash
source .venv/bin/activate
python -c "
from app.services.agent.skills import SkillsLoader
loader = SkillsLoader('app/services/agent/skills/')
descs = loader.get_descriptions()
print(f'Loaded {len(descs.split(chr(10)))} skill lines')
"
```

- [ ] **Step 6: Commit**

```bash
git add -A backend_api_python/
git commit -m "feat: add ~20 financial skills for A-stock/HK/US markets"
```

---

## Task 5: Create Flask Agent Routes + SSE Streaming

**Files:**
- Create: `backend_api_python/app/routes/agent.py` (NEW — Agent chat API with SSE)
- Modify: `backend_api_python/app/routes/__init__.py` — register agent_bp
- Modify: `backend_api_python/app/utils/db_duckdb.py` — add qd_agent_session and qd_agent_message tables

- [ ] **Step 1: Create agent route with SSE streaming**

```python
"""Agent chat API — SSE streaming endpoint."""
from flask import Blueprint, request, Response, stream_with_context, jsonify
import json

agent_bp = Blueprint('agent', __name__)

@agent_bp.route('/sessions', methods=['GET'])
def list_sessions():
    """List all agent sessions."""
    from app.services.agent.session import list_sessions
    return jsonify({"code": 1, "data": list_sessions()})

@agent_bp.route('/sessions', methods=['POST'])
def create_session():
    """Create a new agent session."""
    from app.services.agent.session import create_session
    data = request.get_json()
    session = create_session(title=data.get('title', ''))
    return jsonify({"code": 1, "data": session})

@agent_bp.route('/sessions/<int:session_id>', methods=['GET'])
def get_session(session_id):
    """Get session detail with messages."""
    from app.services.agent.session import get_session_messages
    messages = get_session_messages(session_id)
    return jsonify({"code": 1, "data": messages})

@agent_bp.route('/chat', methods=['POST'])
def agent_chat():
    """Stream agent response via SSE."""
    data = request.get_json()
    session_id = data.get('session_id')
    user_message = data.get('message', '')

    def generate():
        from app.services.agent.loop import AgentLoop
        from app.services.agent.tools import build_registry
        from app.services.agent.providers.chat import ChatLLM
        from app.services.agent.context import ContextBuilder
        from app.services.agent.persistent_memory import PersistentMemory
        from app.services.agent.skills import SkillsLoader
        from app.services.agent.session import save_message

        # Build components
        registry = build_registry()
        llm = ChatLLM()
        memory = PersistentMemory()
        skills_loader = SkillsLoader('app/services/agent/skills/')
        context_builder = ContextBuilder(registry, memory, skills_loader, persistent_memory=memory)

        # Save user message
        save_message(session_id, 'user', user_message)

        # Create loop with event callback for SSE
        def on_event(event_type, event_data):
            yield f"data: {json.dumps({'type': event_type, 'data': event_data})}\n\n"

        loop = AgentLoop(
            registry=registry,
            llm=llm,
            memory=memory,
            event_callback=on_event,
            persistent_memory=memory,
        )

        result = loop.run(user_message, session_id=str(session_id))

        # Save assistant response
        save_message(session_id, 'assistant', result.get('content', ''))

        yield f"data: {json.dumps({'type': 'done', 'data': result})}\n\n"
        yield "data: [DONE]\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive',
        }
    )

@agent_bp.route('/models', methods=['GET'])
def list_models():
    """List available LLM models."""
    from app.services.agent.providers.llm import PROVIDER_MAP
    return jsonify({"code": 1, "data": list(PROVIDER_MAP.keys())})
```

Note: The actual SSE implementation needs careful handling — the `on_event` callback cannot directly `yield` from inside `AgentLoop.run()`. Instead, the loop needs to be adapted to push events to a queue, and the SSE generator reads from that queue. This will need refinement during implementation.

- [ ] **Step 2: Register agent blueprint in routes/__init__.py**

```python
from app.routes.agent import agent_bp
app.register_blueprint(agent_bp, url_prefix='/api/agent')
```

- [ ] **Step 3: Add agent session/message tables to DuckDB schema**

Add the CREATE TABLE statements for `qd_agent_session` and `qd_agent_message` to `db_duckdb.py` init_schema().

- [ ] **Step 4: Test agent API endpoints**

```bash
source .venv/bin/activate
python -c "
from app import create_app
app = create_app()
with app.test_client() as c:
    r = c.get('/api/agent/models')
    print(r.get_json())
"
```

- [ ] **Step 5: Run full test suite**

```bash
pytest tests/ -v
```

- [ ] **Step 6: Commit**

```bash
git add -A backend_api_python/
git commit -m "feat: add Flask agent routes with SSE streaming and DuckDB session storage"
```

---

## Task 6: Create Agent Test Suite

**Files:**
- Create: `backend_api_python/tests/test_agent_tools.py`
- Create: `backend_api_python/tests/test_agent_loop.py`
- Create: `backend_api_python/tests/test_agent_session.py`
- Create: `backend_api_python/tests/test_agent_skills.py`

- [ ] **Step 1: Create test_agent_tools.py**

Test each of the 8 core tools:
- BacktestTool: test execute with mock Flask service
- IndicatorTool: test execute with mock Flask service
- StrategyTool: test execute with mock Flask service
- MarketDataTool: test execute with mock data source
- WebSearchTool: test search returns results (or mock)
- WebReaderTool: test URL fetch (or mock)
- FileTool: test read/write
- CompactTool: test triggers compression
- ToolRegistry: test register/get/get_definitions/execute

- [ ] **Step 2: Create test_agent_loop.py**

Test AgentLoop with mocked LLM:
- Test loop initialization
- Test tool dispatch
- Test context compression (compact)
- Test message history handling

- [ ] **Step 3: Create test_agent_session.py**

Test DuckDB session CRUD:
- Test create_session
- Test list_sessions
- Test save_message / get_session_messages

- [ ] **Step 4: Create test_agent_skills.py**

Test SkillsLoader:
- Test skills directory loading
- Test get_descriptions()
- Test get_content() for a skill

- [ ] **Step 5: Run all tests**

```bash
pytest tests/ -v
```

- [ ] **Step 6: Commit**

```bash
git add -A backend_api_python/
git commit -m "test: add agent module tests (tools, loop, session, skills)"
```

---

## Task 7: Integrate Agent into Flask App Startup + Add LLM Config UI Support

**Files:**
- Modify: `backend_api_python/app/__init__.py` — initialize Agent module on app startup
- Modify: `backend_api_python/app/routes/settings.py` — add LLM config endpoints
- Modify: `backend_api_python/app/utils/db_duckdb.py` — add qd_config entries for LLM config

- [ ] **Step 1: Add Agent initialization to Flask app factory**

In `app/__init__.py`, after `init_db()`:
- Initialize PersistentMemory (create data directory for agent memory)
- Pre-build tool registry on startup (optional, lazy init is also fine)

- [ ] **Step 2: Add LLM config endpoints to settings.py**

Add endpoints:
- `GET /api/settings/llm-config` — return current LLM provider/model settings from DuckDB qd_config
- `POST /api/settings/llm-config` — update LLM provider/model/API key
- `POST /api/settings/llm-test` — test LLM connection (send a simple prompt, verify response)

Store LLM config in `qd_config` table with keys like:
- `llm_provider` (openai/deepseek/qwen/ollama)
- `llm_model` (gpt-4o/deepseek-chat/qwen-plus/etc.)
- `llm_api_key` (encrypted with credential_crypto Fernet)
- `llm_base_url` (for custom endpoints)

- [ ] **Step 3: Add default LLM config entries to DuckDB init_schema()**

Insert default config values after table creation:
```python
# Default LLM config
DuckDBManager.execute_insert(
    "INSERT INTO qd_config (key, value, category) VALUES (?, ?, ?)",
    ["llm_provider", "deepseek", "agent"]
)
DuckDBManager.execute_insert(
    "INSERT INTO qd_config (key, value, category) VALUES (?, ?, ?)",
    ["llm_model", "deepseek-chat", "agent"]
)
```

- [ ] **Step 4: Run tests and verify**

```bash
pytest tests/ -v
```

- [ ] **Step 5: Commit**

```bash
git add -A backend_api_python/
git commit -m "feat: integrate agent into Flask startup, add LLM config endpoints"
```

---

## Task 8: Final Verification + Cleanup

- [ ] **Step 1: Check for remaining Vibe-Trading imports that need adaptation**

```bash
grep -rn "from src\." backend_api_python/app/services/agent/ | head -20
```

Expected: Zero results (all imports should be `from app.services.agent.xxx`)

- [ ] **Step 2: Verify app starts and Agent API is accessible**

```bash
source .venv/bin/activate
python -c "from app import create_app; app = create_app()"
# Then test endpoints
python -c "
from app import create_app
app = create_app()
with app.test_client() as c:
    print(c.get('/api/agent/models').get_json())
    print(c.get('/api/health').get_json())
"
```

- [ ] **Step 3: Run full test suite**

```bash
pytest tests/ -v
```

- [ ] **Step 4: Verify DuckDB schema includes agent tables**

```bash
python -c "
from app.utils.db_duckdb import DuckDBManager
import tempfile, os
with tempfile.TemporaryDirectory() as d:
    DuckDBManager.init(os.path.join(d, 'test.duckdb'))
    DuckDBManager.init_schema()
    tables = DuckDBManager.execute('SELECT table_name FROM information_schema.tables WHERE table_schema = \"main\"')
    table_names = [t[0] for t in tables]
    assert 'qd_agent_session' in table_names
    assert 'qd_agent_message' in table_names
    print('Agent tables created OK')
"
```

- [ ] **Step 5: Push branch**

```bash
git push -u origin feat/phase1a-duckdb-migration
```