# Axi Quant — 策略模拟交易系统设计

> 真实行情 + 模拟下单 + 信号推送通知
> 主文档：[总体设计](2026-05-23-axiquant-reform-main.md)

## 1. 设计目标

替代 Axi Quant 原有实盘交易系统。不接入实际券商账户，只针对用户选定的标的和策略进行模拟交易。所有数据统计基于模拟交易结果。

## 2. 核心模型

```
用户操作：选择标的 + 选择策略/指标 → 创建模拟策略实例 → 启动监控

运行时（每个交易日）：
  守护线程拉取真实行情 → 计算指标值 → 检查买卖条件
  → 触发时：模拟下单 + 更新模拟持仓 + 推送通知
  → 每日收盘：更新净值快照

统计分析：基于模拟数据计算收益率、回撤、夏普比率等
```

## 3. 用户流程

### 3.1 创建模拟策略

1. 用户选择标的股票（如：贵州茅台 600519）
2. 选择策略/指标（如：MACD金叉策略）
3. 设定模拟参数：
   - 初始资金（默认 10 万）
   - 仓位比例（默认 30%）
   - 止损比例（默认 5%）
   - 交易频率（1min / 5min / 日线）
4. 配置推送通知渠道（可选：微信/飞书/钉钉）
5. 系统创建 `qd_sim_strategy` 记录，状态为 `paused`

### 3.2 启动监控

用户点击"启动"或通过 Agent 对话说"帮我启动茅台策略监控"：

1. 系统启动守护线程
2. 状态改为 `running`
3. 交易时段内持续拉取行情、计算指标、检查条件
4. 非交易时段线程休眠，等待下一交易日

### 3.3 信号触发

买卖条件满足时：

1. **模拟下单**：计算模拟买入/卖出价格（使用实时行情）、数量、手续费
2. **记录到 DuckDB**：写入 `qd_sim_trade` + 更新 `qd_sim_position_snapshot`
3. **推送通知**：调用配置的 Webhook 发送信号通知

通知内容示例：
```
【Axi Quant 信号通知】
策略：MACD金叉策略
标的：贵州茅台 (600519)
信号：买入
触发时间：2026-05-23 14:30
模拟买入价：1,856.00
模拟买入量：300股
当前模拟持仓：300股
当前模拟净值：103,200
```

### 3.4 查看统计

用户可在策略详情页或通过 Agent 对话查看：
- 累计收益率 / 年化收益
- 最大回撤 / 夏普比率
- 模拟交割单明细
- 模拟持仓分布
- 信号推送记录
- 每日净值曲线

## 4. DuckDB 数据模型

```sql
-- 模拟策略实例
CREATE TABLE qd_sim_strategy (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    strategy_id INTEGER NOT NULL,        -- 关联 qd_strategy
    indicator_id INTEGER NOT NULL,        -- 关联 qd_indicator
    symbol VARCHAR(20) NOT NULL,          -- 标的代码（如 600519）
    exchange VARCHAR(20) NOT NULL,        -- 市场（a_share / hk / us）
    initial_capital DOUBLE DEFAULT 100000,
    position_ratio DOUBLE DEFAULT 0.3,    -- 单次仓位比例
    stop_loss_pct DOUBLE DEFAULT 0.05,    -- 止损百分比
    timeframe VARCHAR(10) DEFAULT '1d',   -- 1min / 5min / 1d
    notification_config VARCHAR,           -- JSON: 推送渠道配置
    status VARCHAR(10) DEFAULT 'paused',  -- running / paused / stopped
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    stopped_at TIMESTAMP
);

-- 模拟交易记录（每笔模拟买卖）
CREATE TABLE qd_sim_trade (
    id INTEGER PRIMARY KEY,
    sim_strategy_id INTEGER NOT NULL REFERENCES qd_sim_strategy(id),
    symbol VARCHAR(20) NOT NULL,
    trade_type VARCHAR(10) NOT NULL,      -- buy / sell
    price DOUBLE NOT NULL,                -- 模拟成交价
    amount INTEGER NOT NULL,              -- 模拟成交量（股数）
    signal_type VARCHAR(50),              -- 信号类型描述
    signal_time TIMESTAMP,                -- 信号触发时间
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    commission DOUBLE DEFAULT 0,          -- 模拟手续费
    slippage_pct DOUBLE DEFAULT 0,        -- 模拟滑点百分比
    note VARCHAR                          -- 备注
);

-- 模拟持仓快照（每日收盘更新）
CREATE TABLE qd_sim_position_snapshot (
    id INTEGER PRIMARY KEY,
    sim_strategy_id INTEGER NOT NULL REFERENCES qd_sim_strategy(id),
    date DATE NOT NULL,
    total_value DOUBLE NOT NULL,          -- 总资产市值
    cash DOUBLE NOT NULL,                 -- 剩余现金
    positions_json VARCHAR,               -- JSON: 持仓明细 [{symbol, amount, price}]
    daily_return_pct DOUBLE,              -- 日收益率
    cumulative_return_pct DOUBLE,         -- 累计收益率
    max_drawdown_pct DOUBLE,              -- 当前最大回撤
    unrealized_pnl DOUBLE                 -- 未实现盈亏
);

-- 信号推送记录
CREATE TABLE qd_signal_notification (
    id INTEGER PRIMARY KEY,
    sim_strategy_id INTEGER NOT NULL REFERENCES qd_sim_strategy(id),
    signal_type VARCHAR(50) NOT NULL,     -- buy_signal / sell_signal
    signal_time TIMESTAMP NOT NULL,
    notification_channel VARCHAR(20),      -- wechat / feishu / dingding
    notification_content VARCHAR,          -- 推送内容
    notification_status VARCHAR(10),       -- sent / failed / pending
    webhook_response VARCHAR,              -- Webhook 响应
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 5. 守护线程设计

### 5.1 线程模型

沿用 Axi Quant 的 `TradingExecutor` 模式，改造为 `SimStrategyExecutor`：

```python
class SimStrategyExecutor:
    """模拟策略执行器"""

    def __init__(self):
        self.running_strategies = {}  # {sim_strategy_id: thread}
        self.lock = threading.Lock()
        self.max_threads = int(os.getenv('SIM_STRATEGY_MAX_THREADS', '32'))

    def start_strategy(self, sim_strategy_id: int) -> bool:
        """启动模拟策略守护线程"""
        with self.lock:
            if sim_strategy_id in self.running_strategies:
                return False
            if len(self.running_strategies) >= self.max_threads:
                return False

            thread = threading.Thread(
                target=self._run_strategy_loop,
                args=(sim_strategy_id,),
                daemon=True,
                name=f"sim-strategy-{sim_strategy_id}"
            )
            self.running_strategies[sim_strategy_id] = thread
            thread.start()
            return True

    def _run_strategy_loop(self, sim_strategy_id: int):
        """单个策略的运行循环"""
        strategy = self._load_strategy(sim_strategy_id)

        while strategy.status == 'running':
            if self._is_trading_hours(strategy.exchange):
                # 拉取行情
                market_data = self._fetch_market_data(strategy)
                # 计算指标
                indicator_values = self._compute_indicator(strategy, market_data)
                # 检查条件
                signals = self._check_conditions(strategy, indicator_values)

                for signal in signals:
                    # 模拟下单
                    self._execute_sim_trade(strategy, signal)
                    # 推送通知
                    self._send_notification(strategy, signal)

                # 交易时段内按 timeframe 间隔轮询
                time.sleep(self._get_interval(strategy.timeframe))
            else:
                # 非交易时段休眠
                time.sleep(60)  # 每60秒检查一次是否进入交易时段

            # 每日收盘更新快照
            if self._is_market_close(strategy.exchange):
                self._update_daily_snapshot(strategy)
```

### 5.2 行情获取

每个策略根据 `exchange` 和 `symbol` 使用对应的数据加载器：

| exchange | 数据加载器 | 说明 |
|----------|-----------|------|
| a_share | akshare / mootdx | A 股行情 |
| hk | yfinance | 港股行情 |
| us | yfinance | 美股行情 |

行情数据存入 DuckDB `qd_market_data` 表，同一天同一标的不重复获取。

### 5.3 模拟下单计算

```python
def _execute_sim_trade(self, strategy, signal):
    """模拟下单"""
    current_price = self._get_current_price(strategy.symbol)
    # 计算模拟滑点
    slippage_pct = self._get_slippage(strategy.exchange)
    actual_price = current_price * (1 + slippage_pct * signal_direction)

    # 计算模拟手续费
    commission = self._get_commission(strategy.exchange, actual_price, amount)

    # 计算可买/卖数量
    if signal.type == 'buy':
        available_cash = self._get_available_cash(strategy)
        max_amount = int(available_cash * strategy.position_ratio / actual_price / 100) * 100
        amount = max_amount
    elif signal.type == 'sell':
        amount = self._get_current_position(strategy.symbol)

    # 写入 DuckDB
    duckdb_conn.execute("""
        INSERT INTO qd_sim_trade (sim_strategy_id, symbol, trade_type, price, amount,
                                   signal_type, signal_time, commission, slippage_pct)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [strategy.id, strategy.symbol, signal.type, actual_price, amount,
          signal.description, signal.time, commission, slippage_pct])
```

### 5.4 模拟手续费/滑点参数

| 市场 | 手续费 | 滑点 |
|------|--------|------|
| A 股 | 买入万3 + 卖出万3 + 印花税千1 | 0.05% |
| 港股 | 佣金千2 + 交易平台费 + 印花税千1 | 0.1% |
| 美股 | 每股 $0.005（最低 $1） | 0.05% |

参数可配置，存入 `qd_config` 表。

## 6. 推送通知服务

### 6.1 通知渠道实现

```python
class NotificationService:
    """推送通知服务"""

    def send(self, channel: str, config: dict, content: str) -> dict:
        if channel == 'wechat':
            return self._send_wechat(config['webhook_url'], config['key'], content)
        elif channel == 'feishu':
            return self._send_feishu(config['webhook_url'], config['app_id'], config['app_secret'], content)
        elif channel == 'dingding':
            return self._send_dingding(config['webhook_url'], config['token'], content)

    def _send_wechat(self, webhook_url: str, key: str, content: str) -> dict:
        url = f"{webhook_url}?key={key}"
        payload = {
            "msgtype": "markdown",
            "markdown": {"content": content}
        }
        response = httpx.post(url, json=payload, timeout=10)
        return {"status": "sent" if response.status_code == 200 else "failed",
                "response": response.text}

    def _send_feishu(self, webhook_url: str, app_id: str, app_secret: str, content: str) -> dict:
        # 获取 tenant_access_token
        token_resp = httpx.post("https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
                                json={"app_id": app_id, "app_secret": app_secret}, timeout=10)
        token = token_resp.json().get("tenant_access_token")
        # 发送消息
        payload = {"msg_type": "interactive", "card": {"elements": [{"tag": "markdown", "content": content}]}}
        response = httpx.post(webhook_url, headers={"Authorization": f"Bearer {token}"}, json=payload, timeout=10)
        return {"status": "sent" if response.status_code == 200 else "failed",
                "response": response.text}

    def _send_dingding(self, webhook_url: str, token: str, content: str) -> dict:
        url = f"{webhook_url}?access_token={token}"
        payload = {"msgtype": "markdown", "markdown": {"title": "Axi Quant 信号通知", "text": content}}
        response = httpx.post(url, json=payload, timeout=10)
        return {"status": "sent" if response.status_code == 200 else "failed",
                "response": response.text}
```

### 6.2 通知配置存储

每个模拟策略的 `notification_config` 字段存储 JSON：

```json
{
  "channels": [
    {
      "type": "wechat",
      "webhook_url": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send",
      "key": "xxx"
    },
    {
      "type": "feishu",
      "webhook_url": "https://open.feishu.cn/open-apis/bot/v2/hook/xxx",
      "app_id": "xxx",
      "app_secret": "xxx"
    }
  ],
  "enabled": true
}
```

用户可在策略创建页面配置，或在系统设置中配置默认渠道。

## 7. 统计分析

### 7.1 基于 DuckDB 的分析查询

DuckDB 列式存储 + 内置窗口函数非常适合模拟交易统计：

```sql
-- 累计收益率曲线
SELECT date, cumulative_return_pct
FROM qd_sim_position_snapshot
WHERE sim_strategy_id = ?
ORDER BY date;

-- 最大回撤
SELECT MIN(max_drawdown_pct) as max_drawdown
FROM qd_sim_position_snapshot
WHERE sim_strategy_id = ?;

-- 夏普比率（需从每日收益率计算）
SELECT
    AVG(daily_return_pct) / NULLIF(STDDEV(daily_return_pct), 0) * SQRT(252) as sharpe_ratio
FROM qd_sim_position_snapshot
WHERE sim_strategy_id = ?;

-- 模拟交割单
SELECT trade_type, symbol, price, amount, commission, signal_type, executed_at
FROM qd_sim_trade
WHERE sim_strategy_id = ?
ORDER BY executed_at;

-- 信号推送成功率
SELECT
    notification_channel,
    COUNT(*) as total,
    SUM(CASE WHEN notification_status = 'sent' THEN 1 ELSE 0 END) as sent,
    ROUND(SUM(CASE WHEN notification_status = 'sent' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as success_rate
FROM qd_signal_notification
WHERE sim_strategy_id = ?
GROUP BY notification_channel;
```

### 7.2 Agent 对话查询统计

用户可以在 Agent 对话中说：
- "我的茅台策略目前收益如何？"
- "查看我所有策略的夏普比率排名"
- "茅台策略最近的交易记录"

Agent 通过 `strategy_tool` 调用 Flask service 层查询 DuckDB，将结果以表格/图表形式在对话中展示。