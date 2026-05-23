# Axi Quant 改造 — 主实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 Axi Quant + Vibe-Trading 深度融合改造为 Axi Quant 桌面 APP（A股/港股/美股 AI 交易助手）

**Architecture:** 单 Flask 进程后端 + 嵌入式 Agent 模块 + DuckDB 嵌入式数据库 + Vue 3 前端 + Electron 桌面壳

**Tech Stack:** Flask 3, DuckDB, Vue 3 + TypeScript + Ant Design Vue 4 + Pinia, Electron, akshare/yfinance/mootdx, Vibe-Trading Agent 核心（瘦身嵌入）

---

## 阶段概览

改造分为 5 个阶段，每阶段产出可独立测试的软件。阶段之间有严格依赖关系——后一阶段必须在前一阶段完成后开始。

| 阶段 | 名称 | 详细计划 | 依赖 |
|------|------|---------|------|
| 1A | DuckDB 基础迁移 | [Phase 1A 计划](2026-05-23-axiquant-phase1a-duckdb.md) | 无 |
| 1B | Axi Quant 瘦身 + 品牌重命名 | [Phase 1B 计划](2026-05-23-axiquant-phase1b-slimming-brand.md) | Phase 1A |
| 2 | Agent 模块嵌入 | [Phase 2 计划](2026-05-23-axiquant-phase2-agent.md) | Phase 1A + 1B |
| 3 | 模拟交易系统 | [Phase 3 计划](2026-05-23-axiquant-phase3-sim-trading.md) | Phase 1A + 1B |
| 4 | Vue 2→3 前端升级 | [Phase 4 计划](2026-05-23-axiquant-phase4-vue3.md) | Phase 1A + 1B + 2 + 3 |
| 5 | Electron 桌面 APP 封装 | [Phase 5 计划](2026-05-23-axiquant-phase5-electron.md) | Phase 1A + 1B + 2 + 3 + 4 |

### 阶段 1A：DuckDB 基础迁移

**目标**：PostgreSQL → DuckDB，Redis → 去除缓存层。Flask 后端能在 DuckDB 上运行所有现有功能（不含加密货币）。

**关键改动**：
- 重写 `app/utils/db.py`（psycopg2 → duckdb）
- 创建 DuckDBManager + init_schema
- 替换所有 SQL 语法（`%s` → `?`）
- 移除 Redis 依赖（`app/utils/cache.py`、所有 Redis 使用）
- 移除 PostgreSQL 配置（`app/config/database.py`）
- 更新 `requirements.txt`（移除 psycopg2/redis，添加 duckdb）
- 更新 `app/__init__.py`（Flask app factory）

**产出**：Flask 后端使用 DuckDB 运行，所有现有 API 正常工作。

### 阶段 1B：Axi Quant 瘦身 + 品牌重命名

**目标**：剥离加密货币业务，移除不需要的模块，品牌 Axi Quant → Axi Quant。

**关键改动**：
- 移除加密货币交易所适配器（`app/services/live_trading/` 下 binance/okx/bybit/bitget 等）
- 移除 CCXT 数据源（`app/data_sources/crypto.py`）
- 移除加密货币数据提供者（`app/data_providers/crypto.py`）
- 移除 AI 资产分析（`app/services/fast_analysis.py`、`app/routes/fast_analysis.py`）
- 移除交易机器人（`app/services/bot_scripts/`、前端 `views/trading-bot/`）
- 移除 USDT 支付（`app/services/usdt_payment/`）
- 移除 MT5 交易（`app/services/mt5_trading/`）
- 品牌重命名：所有 Axi Quant → Axi Quant

**产出**：瘦身后的 Flask 后端 + 前端，只保留 A 股/港股/美股相关功能。

### 阶段 2：Agent 模块嵌入

**目标**：将 Vibe-Trading Agent 核心瘦身嵌入 Flask 后端。

**关键改动**：
- 创建 `app/services/agent/` 子包（AgentLoop、ToolRegistry、Skill、Providers）
- 瘦身移植 Vibe-Trading Agent 核心代码
- 实现 8 个核心 Agent 工具（桥接 Flask service 层）
- 实现约 20 个金融技能（A 股/港股/美股相关）
- 实现 4 个 LLM Provider（OpenAI/DeepSeek/Qwen/Ollama）
- 实现 SSE 流式响应（Flask → 前端）
- 实现 FTS5 会话记忆
- 新增 Agent 相关 Flask 路由

**产出**：用户可以通过 Flask SSE API 与 Agent 对话。

### 阶段 3：模拟交易系统

**目标**：实现模拟策略创建、守护线程运行、信号推送通知。

**关键改动**：
- 改造 `TradingExecutor` → `SimStrategyExecutor`
- 新增 DuckDB 表（qd_sim_strategy、qd_sim_trade、qd_sim_position_snapshot、qd_signal_notification）
- 新增推送通知服务（微信/飞书/钉钉 Webhook）
- 新增模拟策略 Flask 路由
- 新增行情数据表和查询（akshare/yfinance/mootdx）

**产出**：用户可以创建模拟策略、启动监控守护线程、收到信号推送通知。

### 阶段 4：Vue 2→3 前端升级

**目标**：Vue 2 → Vue 3 + TypeScript，新增 Agent 对话首页、模拟交易页面。

**关键改动**：
- Vue 2 → Vue 3 + Composition API
- Vuex → Pinia
- Ant Design Vue 1.x → 4.x
- JavaScript → TypeScript
- 新增 Agent 对话首页（全新页面）
- 改造策略与实盘页面（实盘→模拟交易）
- 新增 LLM 配置页面（系统设置）
- 移除加密货币前端页面
- 移除 AI 资产分析页面
- 移除交易机器人页面

**产出**：Vue 3 前端，Agent 对话首页可工作，模拟交易页面可工作。

### 阶段 5：Electron 桌面 APP 封装

**目标**：Electron 壳封装，一键安装即用。

**关键改动**：
- 创建 `electron/` 目录结构
- 实现 Flask 子进程管理（spawn + health check）
- 实现系统托盘
- 实现自动更新（electron-updater）
- 实现 PyInstaller 打包 Flask 后端
- 配置 electron-builder（macOS/Windows/Linux 安装包）
- 数据目录管理

**产出**：可分发的桌面 APP 安装包。

---

## 并行执行策略

阶段 2（Agent）和阶段 3（模拟交易）可以并行开发——它们都依赖 Phase 1 的基础，但彼此独立。阶段 4（前端）必须在 2+3 完成后开始，因为前端需要对接后端新 API。阶段 5（Electron）必须在所有其他阶段完成后开始。

```
Phase 1A ─→ Phase 1B ─┬─→ Phase 2 (Agent) ─┬─→ Phase 4 (Vue3) ─→ Phase 5 (Electron)
                       ├─→ Phase 3 (Sim)  ──┤
                       └────────────────────┘
```

## 设计文档索引

所有设计文档位于 `docs/superpowers/specs/`：

| 文档 | 对应阶段 |
|------|---------|
| `2026-05-23-axiquant-reform-main.md` | 全部 |
| `2026-05-23-axiquant-duckdb-migration.md` | Phase 1A |
| `2026-05-23-axiquant-qd-slimming.md` | Phase 1B |
| `2026-05-23-axiquant-brand-renaming.md` | Phase 1B |
| `2026-05-23-axiquant-agent-module.md` | Phase 2 |
| `2026-05-23-axiquant-sim-trading.md` | Phase 3 |
| `2026-05-23-axiquant-vue3-upgrade.md` | Phase 4 |
| `2026-05-23-axiquant-electron-app.md` | Phase 5 |