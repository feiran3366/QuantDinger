# Axi Quant — Axi Quant 瘦身设计

> 加密货币业务剥离 + 功能移除 + 架构简化
> 主文档：[总体设计](2026-05-23-axiquant-reform-main.md)

## 1. 瘦身总览

Axi Quant 原为加密货币量化交易平台。改造后聚焦 A 股/港股/美股个人投资者，需剥离所有加密货币相关业务，移除不再需要的模块，简化架构适配桌面 APP 单用户场景。

## 2. 保留的功能模块

| 模块 | 保留原因 | 改造程度 |
|------|---------|---------|
| 指标市场 | 核心功能，保留 | 微调（本地 DB + 云端预留） |
| 指标 IDE | 核心功能，保留 | 微调（框架升级适配） |
| 策略与实盘 | 核心功能，大改 | 实盘→模拟交易（详见模拟交易设计） |
| 个人中心 | 基础功能 | 微调（简化为单用户） |
| 会员充值 | 商业功能 | 微调（本地 DB + 云端预留） |
| 系统设置 | 基础功能 | 中改（新增 LLM 配置、推送通知配置） |
| 用户认证 | 基础功能 | 微调（简化为单用户，预留云端） |
| 回测引擎 | 核心功能 | 中改（数据源扩展到 akshare/yfinance） |

## 3. 移除的功能模块

| 模块 | 移除原因 | 影响范围 |
|------|---------|---------|
| AI 资产分析（首页） | 被 Agent 对话替代 | 前端首页、后端 fast_analysis.py、相关路由 |
| 交易机器人 | 不再需要 | 前端页面、后端相关路由和服务 |
| 加密货币交易所适配器 | 业务聚焦变更 | `app/services/live_trading/` 下 binance/okx/bybit/bitget 等 |
| CCXT 数据源 | 替换为 akshare/yfinance/mootdx | `app/data_sources/` CCXT 相关 |
| 加密货币数据提供者 | 业务聚焦变更 | `app/data_providers/` crypto 相关 |
| 加密货币实盘交易逻辑 | 业务聚焦变更 | TradingExecutor 中加密交易相关代码 |

## 4. 架构简化改造

### 4.1 PostgreSQL → DuckDB

详见 [DuckDB迁移设计](2026-05-23-axiquant-duckdb-migration.md)

**核心改动**：
- 所有 `psycopg2` 代码替换为 `duckdb` 代码
- 连接池管理去除，改为轻量连接管理器
- SQL 语法适配（PostgreSQL `%s` → DuckDB `?`）
- 数据库初始化从 Docker entrypoint → APP 首次启动自动创建

### 4.2 Redis → 去除缓存层

单用户桌面 APP，无需分布式缓存。所有原来走 Redis 的数据改为直接存取 DuckDB：

| 原 Redis 用途 | 新方案 |
|---------------|--------|
| 行情价格缓存 | DuckDB `qd_market_data` 表，同日同标的只获取一次 |
| 信号去重缓存 | DuckDB 查询 `qd_sim_trade` 表检查是否已触发 |
| 会话存储 | DuckDB `qd_agent_session` / `qd_agent_message` 表 |
| Pub-Sub 通信 | 不需要，所有模块同进程内 Python 函数调用 |

### 4.3 多用户简化

桌面 APP 单用户场景，简化用户相关逻辑：

| 原逻辑 | 新逻辑 |
|--------|--------|
| 多用户隔离（所有表含 user_id） | 保留 user_id 字段但默认只有1个用户，预留云端多用户 |
| 角色权限体系（admin/manager/user/viewer） | 默认 user 角色，权限检查简化 |
| 用户注册/登录流程 | 保留简化版，桌面 APP 自动创建默认用户 |
| 用户间策略/指标隔离 | 保留字段但实际只有一个用户 |

**设计原则**：字段和接口保留，方便未来对接云端服务器时启用多用户功能，但当前桌面版本默认单用户、简化权限。

### 4.4 Docker Compose 简化

原 Docker Compose 多服务编排（postgres + redis + backend + frontend）→ 桌面 APP 单进程。

Docker Compose 仅用于开发环境（可选），不再用于生产部署。

## 5. 后端代码清理

### 5.1 移除的文件/目录

```
app/services/live_trading/
├── binance.py            # 移除
├── binance_spot.py       # 移除
├── okx.py                # 移除
├── bybit.py              # 移除
├── bitget.py             # 移除
├── factory.py            # 移除（加密交易工厂）
└── base.py               # 保留（抽象基类，模拟交易将继承）

app/data_sources/
├── ccxt_adapter.py       # 移除
├── ...                   # CCXT 相关全部移除

app/data_providers/
├── crypto_*.py           # 移除（加密数据提供者）

app/routes/
├── crypto_*.py           # 移除（加密交易路由）
├── ai_analysis.py        # 移除（AI资产分析路由，被Agent替代）

app/services/
├── fast_analysis.py      # 移除（AI资产分析服务）
├── crypto_*.py            # 移除（加密交易服务）
```

### 5.2 改造的文件

```
app/services/trading_executor.py
  → 改造为 SimStrategyExecutor（模拟策略执行器）
  → 移除所有加密交易逻辑
  → 移除 Redis 价格缓存，改为 DuckDB 查询
  → 移除信号去重 Redis 缓存，改为 DuckDB 查询

app/services/strategy.py
  → 保留策略 CRUD
  → 移除实盘交易启动逻辑
  → 新增模拟策略创建接口

app/services/strategy_lifecycle.py
  → 保留策略生命周期管理
  → 改造启动/停止逻辑为模拟策略守护线程

app/utils/db.py
  → 完全重写：psycopg2 → duckdb
  → 移除连接池管理
  → 新增 DuckDBManager

app/utils/cache.py
  → 移除 Redis 缓存相关代码
  → 去除整个文件（不需要缓存层）
```

### 5.3 路由改造

Flask Blueprint 路由改造：

```
保留/改造：
  auth.py          → 保留，简化为单用户
  strategy.py      → 改造，模拟策略 CRUD + 启停
  indicator.py     → 保留
  backtest.py      → 保留，数据源扩展
  dashboard.py     → 改造，去掉加密数据
  config.py        → 新增，LLM 配置 + 推送通知配置

新增：
  agent.py         → Agent 对话 API（SSE 流式）
  sim_strategy.py  → 模拟策略 API
  notification.py  → 推送通知 API

移除：
  crypto_*.py      → 移除
  ai_analysis.py   → 移除
  trading_bot.py   → 移除
```

## 6. 回测引擎数据源扩展

现有回测引擎使用 CCXT 获取加密货币数据。改造后需要扩展数据源到 A 股/港股/美股：

### 6.1 数据源适配器

```
app/data_sources/
├── base.py              # BaseDataSource 抽象基类（保留）
├── akshare_adapter.py   # 新增：A 股数据获取
├── yfinance_adapter.py  # 新增：美股/港股数据获取
├── mootdx_adapter.py    # 新增：A 股实时行情
└── factory.py           # 改造：根据 exchange 字段分派数据源
```

### 6.2 factory 分派逻辑

```python
def get_data_source(exchange: str) -> BaseDataSource:
    if exchange == 'a_share':
        return AkShareAdapter()
    elif exchange == 'hk':
        return YFinanceAdapter()
    elif exchange == 'us':
        return YFinanceAdapter()
    else:
        raise ValueError(f"Unsupported exchange: {exchange}")
```

### 6.3 回测引擎适配

回测引擎的行情获取接口改造：

```python
# 原：CCXT 获取加密货币 OHLCV
candles = ccxt_exchange.fetch_ohlcv(symbol, timeframe, since, limit)

# 新：根据 exchange 选择数据源
def fetch_ohlcv(self, symbol, exchange, timeframe, start_date, end_date):
    data_source = DataSourceFactory.get_data_source(exchange)
    return data_source.fetch_ohlcv(symbol, timeframe, start_date, end_date)
```

## 7. 交易执行器改造

### 7.1 TradingExecutor → SimStrategyExecutor

```python
class SimStrategyExecutor:
    """模拟策略执行器"""

    def __init__(self):
        self.running_strategies = {}  # {sim_strategy_id: thread}
        self.lock = threading.Lock()
        self.max_threads = int(os.getenv('SIM_STRATEGY_MAX_THREADS', '32'))
        self._db_manager = DuckDBManager

    # 详见模拟交易设计文档
```

### 7.2 关键差异

| 原 TradingExecutor | 新 SimStrategyExecutor |
|-------------------|------------------------|
| 调用交易所 API 下单 | 模拟下单（写入 DuckDB） |
| Redis 价格缓存 | DuckDB 行情数据查询 |
| Redis 信号去重 | DuckDB 交易记录查询去重 |
| 加密货币交易所适配 | akshare/yfinance/mootdx 数据源 |
| 多用户策略隔离 | 单用户，保留 user_id 字段 |

## 8. 数据库 Schema 清理

### 8.1 移除的表

从 `migrations/init.sql` 中移除所有加密货币相关表：
- 加密行情相关表
- 加密持仓相关表
- 交易所订单/账户表
- 加密交易记录表

### 8.2 改造的表

- `qd_strategy` — 新增模拟交易参数字段
- `qd_user` — 简化权限字段

### 8.3 新增的表

- `qd_sim_strategy`
- `qd_sim_trade`
- `qd_sim_position_snapshot`
- `qd_signal_notification`
- `qd_market_data`
- `qd_agent_session`
- `qd_agent_message`
- `qd_config`

详见 [DuckDB迁移设计](2026-05-23-axiquant-duckdb-migration.md)