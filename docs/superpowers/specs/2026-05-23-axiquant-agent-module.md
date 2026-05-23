# Axi Quant — Agent 模块嵌入设计

> Vibe-Trading Agent 核心瘦身嵌入 Flask 后端
> 主文档：[总体设计](2026-05-23-axiquant-reform-main.md)

## 1. 嵌入策略

Vibe-Trading 的 Agent 核心不是作为独立服务运行，而是作为 Flask 后端的 Python 子包嵌入。Agent 模块位于 `app/services/agent/`，与 Flask service 层的其他模块（策略、指标、回测等）同级。

**核心原则**：
- Agent 工具的 `execute()` 直接调用 Flask service 层函数，不走 HTTP
- Agent 对话的 SSE 流式响应通过 Flask `stream_with_context` 实现
- Agent 会话记忆使用独立 SQLite FTS5 文件（`axiquant_memory.db`），与 DuckDB 主数据库共存

## 2. Vibe-Trading 瘦身清单

### 2.1 保留

| 能力 | 原位置 | 嵌入位置 | 改造程度 |
|------|--------|----------|---------|
| AgentLoop (ReAct循环) | `agent/src/agent/loop.py` | `app/services/agent/loop.py` | 适配Flask SSE |
| ToolRegistry + 注册机制 | `agent/src/agent/tools.py` | `app/services/agent/tools.py` | 瘦身工具集 |
| Skill调度系统 | `agent/src/skills/` | `app/services/agent/skills/` | 筛选保留~20个 |
| LLM Provider适配层 | `agent/src/providers/` | `app/services/agent/providers/` | 保留4个提供商 |
| 5层上下文压缩 | `agent/src/agent/context.py` | `app/services/agent/context.py` | 无改造 |
| FTS5会话记忆 | `agent/src/memory/` | `app/services/agent/memory.py` | 文件路径调整 |
| 数据源加载器 | `agent/src/tools/` + `agent/backtest/loaders/` | `app/services/agent/data_sources/` | 保留3个：akshare/yfinance/mootdx |
| trade_journal技能 | `agent/src/skills/` | `app/services/agent/skills/trade-journal/` | 无改造 |

### 2.2 剥离

| 能力 | 原位置 | 剥离原因 |
|------|--------|---------|
| FastAPI服务器框架 | `agent/api_server.py` | 单进程Flask，不需要独立API服务 |
| CLI/TUI交互界面 | `agent/cli.py` | 桌面APP有自己的UI |
| MCP服务器 | `agent/mcp_server.py` | 桌面APP不需要MCP协议 |
| 29个Swarm预设 | `agent/src/swarm/presets/` | 保留3-5个A股相关，其余剥离 |
| Swarm编排框架 | `agent/src/swarm/` | 简化保留DAG执行引擎 |
| Shadow Account系统 | `agent/src/shadow_account/` | 功能与复盘需求重叠，trade_journal更合适 |
| Alpha Zoo基准测试 | `agent/src/factors/` + `agent/src/tools/alpha_bench.py` | 不需要批量Alpha基准 |
| 452个预构建Alpha | `agent/src/factors/` | 过重，不符合A股个人投资者定位 |
| 10个回测引擎 | `agent/backtest/engines/` | 使用Axi Quant现有回测 |
| Options/portfolio引擎 | `agent/backtest/engines/options_portfolio.py` | 不需要 |
| Desktop/Electron壳 | `desktop/` | 使用新的Electron壳 |
| React前端 | `frontend/` | 使用Vue 3 |
| 加密货币相关技能 | 多个技能文件 | 业务聚焦A股/港股/美股 |
| Bash工具 | `agent/src/tools/bash.py` | 桌面APP安全考虑，不需要shell执行 |
| hypothesis工具 | `agent/src/tools/hypothesis.py` | 过于学术化 |
| session_search工具 | `agent/src/tools/session_search.py` | 合入memory模块 |

## 3. 目录结构

```
app/services/agent/
├── loop.py              # AgentLoop — ReAct 对话循环
├── context.py           # ContextBuilder — 5 层上下文压缩
├── tools.py             # ToolRegistry — 工具注册与调度
├── config.py            # Agent 配置（LLM 选择、模型参数等）
│
├── providers/           # LLM 适配层
│   ├── base.py          # BaseLLMProvider 抽象基类
│   ├── openai.py        # OpenAI (GPT-4o/o3)
│   ├── deepseek.py      # DeepSeek
│   ├── qwen.py          # Qwen/DashScope
│   └── ollama.py        # Ollama 本地模型
│
├── skills/              # 金融技能（瘦身后的 markdown 文件）
│   ├── a-share/         # A 股相关技能
│   │   ├── akshare-data.md       # akshare 数据获取
│   │   ├── mootdx-data.md        # mootdx 实时行情
│   │   ├── a-share-screening.md  # A 股筛选
│   │   └── a-share-fundamental.md # A 股基本面
│   ├── hk-us/           # 港股美股技能
│   │   ├── yfinance-data.md      # yfinance 数据获取
│   │   ├── hk-stock-analysis.md  # 港股分析
│   │   └── us-stock-analysis.md  # 美股分析
│   ├── technical/       # 技术分析技能
│   │   ├── chanlun.md            # 缠论
│   │   ├── ichimoku.md           # 一目均衡
│   │   ├── smc.md                # 智能资金概念
│   │   ├── candlestick.md        # K线形态
│   │   └── technical-basic.md    # 基础技术指标
│   ├── fundamental/     # 基本面分析技能
│   │   ├── financial-statement.md # 财报分析
│   │   ├── valuation-model.md    # 估值模型
│   │   ├── earnings-forecast.md  # 盈利预测
│   │   └── dividend-analysis.md  # 分红分析
│   ├── macro/           # 宏观行业技能
│   │   ├── macro-analysis.md     # 宏观分析
│   │   ├── sector-rotation.md    # 板块轮动
│   │   └── geopolitical-risk.md  # 地缘风险
│   ├── indicator-gen/   # 指标生成技能
│   │   ├── strategy-generate.md  # 策略生成
│   │   └── pine-script.md        # Pine Script
│   ├── trade-journal/   # 交易日志/复盘技能
│   │   ├── trade-journal.md      # 交易日志分析
│   │   └── behavioral-bias.md    # 行为偏差诊断
│   └── backtest/        # 回测诊断技能
│       ├── backtest-diagnose.md  # 回测诊断
│       └── execution-model.md    # 执行模型
│
├── tools/               # Agent 工具（8 个核心工具）
│   ├── backtest_tool.py         # 调用 Flask 回测服务
│   ├── indicator_tool.py        # 指标创建/编辑/回测
│   ├── strategy_tool.py         # 策略创建/启动/停止模拟
│   ├── market_data_tool.py      # 行情数据获取
│   ├── web_search_tool.py       # 网络搜索（新闻/研报）
│   ├── web_reader_tool.py       # 网页内容抓取
│   ├── file_tool.py             # 文件读写（财报上传等）
│   └── compact_tool.py          # 上下文压缩
│
├── data_sources/         # 数据源加载器（从 Vibe-Trading 移植）
│   ├── akshare_loader.py        # akshare 数据获取
│   ├── yfinance_loader.py       # yfinance 数据获取
│   ├── mootdx_loader.py         # mootdx 数据获取
│   └── base_loader.py           # BaseDataLoader 抽象基类
│
├── memory.py            # FTS5 会话记忆
└── session.py           # Agent 会话管理（存入 DuckDB）
```

## 4. 核心工具设计

### 4.1 工具→Flask 桥接方式

每个工具的 `execute()` 方法直接调用 Flask service 层的 Python 函数，不走 HTTP API：

```python
class IndicatorTool(BaseTool):
    name = "indicator"
    description = "创建、编辑、回测指标"
    parameters = {
        "action": {"type": "string", "enum": ["create", "edit", "backtest"]},
        "code": {"type": "string"},
        "name": {"type": "string"},
        "symbol": {"type": "string"},
        "period": {"type": "string"}
    }

    def execute(self, params):
        from app.services.indicator import create_indicator, run_backtest
        if params["action"] == "create":
            return create_indicator(params["code"], params["name"])
        elif params["action"] == "backtest":
            return run_backtest(params["indicator_id"], params["symbol"], params["period"])
```

### 4.2 8 个核心工具详细说明

| 工具 | 功能 | 调用的 Flask Service |
|------|------|---------------------|
| backtest_tool | 运行回测、获取回测结果 | `app.services.backtest.run_backtest()` |
| indicator_tool | 创建/编辑/回测指标 | `app.services.indicator.*` |
| strategy_tool | 创建模拟策略、启动/停止监控 | `app.services.strategy.*` + `app.services.sim_strategy.*` |
| market_data_tool | 获取行情数据（akshare/yfinance/mootdx） | `app.services.agent.data_sources.*` |
| web_search_tool | 搜索新闻/研报 | `ddgs` (DuckDuckGo Search) |
| web_reader_tool | 抓取网页内容 | `httpx` + HTML→Markdown |
| file_tool | 文件读写（财报上传、交割单导入） | DuckDB Parquet/CSV 直接读取 + 文件系统 |
| compact_tool | 上下文压缩 | Agent 内部 `context.py` |

### 4.3 strategy_tool 特殊设计

`strategy_tool` 是 Agent→Flask 的关键桥接工具，支持全链路闭环：

```python
class StrategyTool(BaseTool):
    # Agent 可以通过对话完成：
    # "帮我用MACD策略监控贵州茅台"
    # → 创建指标 → 创建模拟策略 → 启动守护线程 → 推送通知配置

    def execute(self, params):
        from app.services.sim_strategy import (
            create_sim_strategy, start_monitoring, stop_monitoring
        )
        if params["action"] == "create":
            return create_sim_strategy(
                indicator_id=params["indicator_id"],
                symbol=params["symbol"],
                initial_capital=params.get("initial_capital", 100000),
                position_ratio=params.get("position_ratio", 0.3),
                stop_loss_pct=params.get("stop_loss_pct", 0.05),
            )
        elif params["action"] == "start":
            return start_monitoring(params["sim_strategy_id"])
        elif params["action"] == "stop":
            return stop_monitoring(params["sim_strategy_id"])
        elif params["action"] == "status":
            return get_sim_strategy_status(params["sim_strategy_id"])
```

## 5. LLM Provider 适配层

### 5.1 抽象基类

```python
class BaseLLMProvider:
    def __init__(self, config: dict):
        self.api_key = config.get("api_key")
        self.base_url = config.get("base_url")
        self.model = config.get("model")

    async def chat(self, messages: list, tools: list = None, stream: bool = True) -> AsyncIterator:
        raise NotImplementedError

    async def chat_completion(self, messages: list, tools: list = None) -> dict:
        raise NotImplementedError
```

### 5.2 配置管理

LLM 配置存储在 DuckDB `qd_config` 表中：

```sql
qd_config (key, value, category, created_at, updated_at)
```

用户在系统设置页面选择 LLM 提供商，配置 API Key / Base URL / 模型名称。Agent 启动时从 DuckDB 读取配置，选择对应的 Provider。

### 5.3 Provider 连接测试

系统设置页面提供"测试连接"按钮，验证 API Key 是否有效、模型是否可用。测试结果即时反馈。

## 6. Skill 系统设计

### 6.1 技能筛选原则

从 Vibe-Trading 的 75 个技能中筛选保留约 20 个，筛选原则：

1. **与 A 股/港股/美股投资决策直接相关**
2. **Agent 对话中自然触发，不是批量/学术化操作**
3. **中文场景优先**

### 6.2 保留技能清单（约 20 个）

**数据源（3）**：akshare-data, mootdx-data, yfinance-data
**A股/港股/美股（5）**：a-share-screening, a-share-fundamental, hk-stock-analysis, us-stock-analysis, sector-rotation
**技术分析（5）**：chanlun, ichimoku, smc, candlestick, technical-basic
**基本面分析（4）**：financial-statement, valuation-model, earnings-forecast, dividend-analysis
**宏观（2）**：macro-analysis, geopolitical-risk
**指标/策略生成（2）**：strategy-generate, pine-script
**交易复盘（2）**：trade-journal, behavioral-bias
**回测（1）**：backtest-diagnose

### 6.3 技能加载机制

Skill 文件为 Markdown 格式，按目录组织。AgentLoop 在构建上下文时，根据用户意图匹配相关技能，将技能内容注入 system prompt。技能匹配使用关键词 + 语义路由。

## 7. Swarm 多 Agent 编排

### 7.1 保留的 Swarm 预设（3-5 个）

从 29 个预设中保留 A 股投资相关的：

| 预设名 | 团队结构 | 用途 |
|--------|---------|------|
| equity_research_team | 宏观分析师→板块分析师→选股师→研究编辑 | 股票研究全流程 |
| investment_committee | 牛方/熊方辩论→风控审核→PM决策 | 投资决策辩论 |
| quant_strategy_desk | 筛选→因子研究→回测→风险审计 | 量化策略开发 |

### 7.2 Swarm 框架简化

保留 DAG 执行引擎和并发调度，剥离不必要的复杂性：
- 保留：DAG拓扑排序、并行层执行、超时保护、取消支持
- 剥离：29个预设YAML、背景守护线程管理、多层Deadline机制

## 8. SSE 流式响应实现

### 8.1 Flask SSE

Agent 对话使用 Flask SSE 流式响应：

```python
from flask import Response, stream_with_context

@app.route('/api/agent/chat', methods=['POST'])
def agent_chat():
    session_id = request.json['session_id']
    user_message = request.json['message']

    def generate():
        for chunk in agent_loop.run_stream(session_id, user_message):
            yield f"data: {json.dumps(chunk)}\n\n"
        yield "data: [DONE]\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'}
    )
```

### 8.2 前端接收

Vue 3 前端使用 `fetch` + `ReadableStream` 解析 SSE：

```typescript
async function sendAgentMessage(sessionId: string, message: string) {
  const response = await fetch('/api/agent/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message })
  })

  const reader = response.body!.getReader()
  const decoder = new TextDecoder()

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    const text = decoder.decode(value)
    // 解析 SSE 事件，实时更新对话 UI
    parseSSEEvents(text)
  }
}
```

## 9. 会话记忆管理

### 9.1 双层记忆

- **DuckDB**：长期结构化数据（会话列表、会话元信息）— `qd_agent_session` 表
- **SQLite FTS5**：跨会话语义检索记忆 — `axiquant_memory.db` 文件

### 9.2 会话流程

1. 用户发送消息 → 创建/恢复 `qd_agent_session`
2. AgentLoop 运行 → 每条消息存入 DuckDB `qd_agent_message`
3. AgentLoop 检索记忆 → 从 SQLite FTS5 搜索历史相关内容
4. AgentLoop 写入记忆 → 重要结论/偏好存入 SQLite FTS5
5. 用户可浏览历史会话 → 从 DuckDB 查询会话列表