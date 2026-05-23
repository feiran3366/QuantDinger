# Axi Quant 改造方案 — 总体设计

> 基于 Axi Quant + Vibe-Trading 深度融合改造
> 日期：2026-05-23

## 1. 产品定位

面向 **A股、港股、美股** 个人投资者的 AI 交易助手。从宏观行业到个股精选、从指标研发到实盘监控、从策略执行到复盘迭代，全链路覆盖投资决策周期。

## 2. 改造原则

1. **统一单进程系统** — 不做双后端，Flask 单进程 + Agent 模块内嵌
2. **嵌入式部署** — DuckDB 替代 PostgreSQL，桌面 APP 一键安装即用
3. **双向瘦身** — Axi Quant 剥离加密货币业务，Vibe-Trading 剥离冗余能力，各取所需融合
4. **模拟交易模式** — 不接券商账户，真实行情 + 模拟下单 + 信号推送通知
5. **品牌重命名** — 所有 Axi Quant 标识改为 Axi Quant

## 3. 系统架构概览

```
┌────────── Electron 桌面外壳 ──────────┐
│                                          │
│  Vue 3 Frontend (Ant Design Vue + TS)   │
│  ├ 首页：Agent 对话                     │
│  ├ 指标市场                             │
│  ├ 指标 IDE                             │
│  ├ 策略与实盘（模拟交易）               │
│  ├ 个人中心 / 会员充值 / 系统设置       │
│                                          │
│  Flask 单进程后端                        │
│  ├ Axi Quant 核心（瘦身保留）          │
│  │   ├ 策略 CRUD/生命周期               │
│  │   ├ 回测执行                         │
│  │   ├ 模拟交易守护线程                 │
│  │   ├ 推送通知                         │
│  │   ├ 指标存储/版本管理               │
│  │   └ 用户认证                         │
│  │                                       │
│  ├ Agent 模块（Vibe-Trading 瘦身嵌入）  │
│  │   ├ ReAct 循环                       │
│  │   ├ Skill 调度                       │
│  │   ├ 8 个核心工具                     │
│  │   ├ LLM 适配层（4 个提供商）         │
│  │   ├ 5 层上下文压缩                   │
│  │   └ 会话记忆                         │
│  │                                       │
│  └ 内部 Python 函数调用桥接             │
│                                          │
│  DuckDB (嵌入式单文件数据库)             │
│                                          │
└──────────────────────────────────────────┘
```

## 4. 核心模块概览

| 模块 | 来源 | 改造程度 | 详细设计 |
|------|------|---------|----------|
| Trading Agent | Vibe-Trading 瘦身嵌入 | 全新 | → [Agent模块设计](2026-05-23-axiquant-agent-module.md) |
| 指标 IDE | Axi Quant 保留 | 微调（框架升级） | → [前端升级设计](2026-05-23-axiquant-vue3-upgrade.md) |
| 指标市场 | Axi Quant 保留 | 微调（本地DB） | 同上 |
| 策略与实盘 | Axi Quant 大改 | 模拟交易重设计 | → [模拟交易设计](2026-05-23-axiquant-sim-trading.md) |
| 推送通知 | Axi Quant 新增 | 新增 | 同上 |
| 复盘分析 | Vibe-Trading trade_journal | Agent 技能内实现 | → [Agent模块设计](2026-05-23-axiquant-agent-module.md) |
| 个人中心/会员 | Axi Quant 保留 | 本地DB + 云端预留 | → [前端升级设计](2026-05-23-axiquant-vue3-upgrade.md) |
| 系统设置 | Axi Quant 保留 + 扩展 | 新增LLM配置 | 同上 |
| DuckDB 数据层 | 全新 | PostgreSQL→DuckDB | → [DuckDB迁移设计](2026-05-23-axiquant-duckdb-migration.md) |
| Vue 3 前端 | Axi Quant 升级 | Vue 2→3 + TS | → [前端升级设计](2026-05-23-axiquant-vue3-upgrade.md) |
| Electron 封装 | 全新 | 桌面APP壳 | → [Electron设计](2026-05-23-axiquant-electron-app.md) |

## 5. Axi Quant 瘦身概览

→ 详细清单见 [Axi Quant瘦身设计](2026-05-23-axiquant-qd-slimming.md)

**保留**：指标市场、指标IDE、策略与实盘（改造）、个人中心、会员充值、系统设置、IBKR适配器、Alpaca适配器、回测引擎、用户认证

**剥离**：加密货币全系列（交易所适配器、CCXT数据源、实盘交易逻辑、数据提供者）、AI资产分析模块、交易机器人、PostgreSQL、Redis、多用户隔离、角色权限体系、Docker Compose多服务编排

## 6. Vibe-Trading 瘦身概览

→ 详细清单见 [Agent模块设计](2026-05-23-axiquant-agent-module.md)

**保留**：AgentLoop、ToolRegistry、Skill调度、LLM适配层（4提供商）、5层上下文压缩、FTS5会话记忆、数据源加载器（akshare/yfinance/mootdx）、trade_journal技能、约20个A股相关技能markdown

**剥离**：FastAPI服务器框架、CLI/TUI、MCP服务器、29个Swarm预设（保留3-5个）、Shadow Account、Alpha Zoo基准测试、10个回测引擎、Options/portfolio引擎、Desktop/Electron壳、React前端、加密货币相关技能和工具

## 7. 品牌重命名概览

→ 详细清单见 [品牌重命名设计](2026-05-23-axiquant-brand-renaming.md)

Axi Quant → Axi Quant，所有标识（包名、数据库文件名、目录路径、UI文本、安装包名等）统一替换。

## 8. 技术栈汇总

| 层 | 技术 | 来源 |
|----|------|------|
| 桌面壳 | Electron | 新增 |
| 前端 | Vue 3 + TypeScript + Ant Design Vue 4 + Pinia | Axi Quant 升级 |
| 后端 | Flask 3 + Gunicorn（开发时 Flask dev server） | Axi Quant 保留 |
| Agent | ReAct loop + Skill + Tool + LLM providers | Vibe-Trading 瘦身嵌入 |
| 数据库 | DuckDB（嵌入式单文件） | 新增 |
| 会话记忆 | SQLite FTS5 | Vibe-Trading 保留 |
| 行情数据 | akshare + mootdx + yfinance | Vibe-Trading 数据加载器 |
| LLM | OpenAI + DeepSeek + Qwen + Ollama | Vibe-Trading LLM适配层 |
| 推送通知 | 企业微信/飞书/钉钉 Webhook | 新增 |

## 9. 子设计文档索引

| 文档 | 内容 |
|------|------|
| [Agent模块设计](2026-05-23-axiquant-agent-module.md) | Vibe-Trading瘦身嵌入、工具/技能筛选、桥接方式、LLM适配 |
| [模拟交易设计](2026-05-23-axiquant-sim-trading.md) | 模拟交易流程、DuckDB数据模型、推送通知实现 |
| [DuckDB迁移设计](2026-05-23-axiquant-duckdb-migration.md) | PostgreSQL→DuckDB、完整表结构、数据目录 |
| [前端升级设计](2026-05-23-axiquant-vue3-upgrade.md) | Vue 2→3迁移、页面迁移优先级、Agent对话UI |
| [Axi Quant瘦身设计](2026-05-23-axiquant-qd-slimming.md) | 加密货币剥离、功能移除、简化改造 |
| [Electron桌面APP设计](2026-05-23-axiquant-electron-app.md) | 启动流程、系统托盘、自动更新、安装包 |
| [品牌重命名设计](2026-05-23-axiquant-brand-renaming.md) | 所有标识替换清单 |