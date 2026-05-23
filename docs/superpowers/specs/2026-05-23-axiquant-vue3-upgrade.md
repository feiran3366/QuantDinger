# Axi Quant — Vue 2 → Vue 3 前端升级设计

> 渐进式迁移，不一次性重写
> 主文档：[总体设计](2026-05-23-axiquant-reform-main.md)

## 1. 升级策略

渐进式迁移，按优先级逐页改造。基础设施先升级，页面后迁移。

## 2. 基础设施升级

### 2.1 框架升级

| 当前 | 目标 | 说明 |
|------|------|------|
| Vue 2 | Vue 3 | Composition API 为主 |
| JavaScript | TypeScript | 逐步引入 TS，新增页面强制 TS |
| Vuex | Pinia | Vue 3 推荐状态管理 |
| Ant Design Vue 1.x | Ant Design Vue 4.x | Vue 3 兼容版 |
| Vue Router 3 | Vue Router 4 | 路由守卫适配 |
| Webpack | Vite（可选） | 构建速度大幅提升，但改动较大 |

### 2.2 构建工具选择

当前 AxiQuant-Vue 使用 Webpack（vue.config.js）。迁移到 Vite 是趋势但改动较大。

建议：**先在 Vue 3 + Webpack 下完成功能迁移，最后可选迁移到 Vite**。避免同时做框架升级 + 构建工具迁移的双重风险。

### 2.3 国际化

Axi Quant 现有 8 种语言的 i18n 文件。Vue 3 下继续使用 `vue-i18n`（v9 版本兼容 Vue 3）。新增页面（Agent 对话）的 i18n 文件按现有模式添加。

## 3. 页面迁移优先级与改造程度

### 3.1 优先级排序

| 优先级 | 页面 | 改造程度 | 说明 |
|--------|------|---------|------|
| P0 | 首页（Agent 对话） | **全新开发** | 替代原 AI 资产分析，是产品核心入口 |
| P1 | 策略与实盘 | **大改** | 实盘→模拟交易，UI 重设计 |
| P2 | 系统设置 | **中改** | 新增 LLM 配置页面 |
| P3 | 指标 IDE | **微调** | 框架升级适配，功能保持 |
| P4 | 指标市场 | **微调** | 框架升级适配，功能保持 |
| P5 | 个人中心 | **微调** | 框架升级适配，简化为单用户 |
| P6 | 会员充值 | **微调** | 框架升级适配，功能保持 |

### 3.2 移除的页面

| 页面 | 原因 |
|------|------|
| AI 资产分析（首页） | 被 Agent 对话替代 |
| 交易机器人 | 功能移除 |
| 加密货币相关页面 | 业务剥离 |

## 4. Agent 对话首页设计

### 4.1 页面布局

```
┌────────────────── Axi Quant — Agent 对话 ──────────────────┐
│                                                                │
│  ┌── 快捷入口 ───────────────────────────────────────────┐  │
│  │                                                        │  │
│  │  [行业研究]    [股票筛选]    [个股分析]                  │  │
│  │                                                        │  │
│  │  [财报分析]    [指标生成]    [交易复盘]                  │  │
│  │                                                        │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                                │
│  ┌── 对话区域 ───────────────────────────────────────────┐  │
│  │                                                        │  │
│  │  User: 分析贵州茅台近3年的基本面                       │  │
│  │                                                        │  │
│  │  Agent: 正在获取茅台基本面数据...                       │  │
│  │                                                        │  │
│  │  ───────────────────────────────────────────           │  │
│  │  ## 贵州茅台 (600519) 基本面分析                       │  │
│  │                                                        │  │
│  │  [ECharts 图表: 营收/净利润趋势]                       │  │
│  │                                                        │  │
│  │  估值：PE 28.5 | PB 9.2 | ROE 31.2%                    │  │
│  │                                                        │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                                │
│  ┌── 输入框 ─────────────────────────────────────────────┐  │
│  │  [输入消息...]                           [发送] [附件] │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                                │
│  ┌── 侧边栏（历史会话） ────────────────────────────────┐  │
│  │  今天的会话                                           │  │
│  │  ├ 贵州茅台基本面分析                                 │  │
│  │  ├ A股新能源板块研究                                  │  │
│  │  └ MACD策略回测诊断                                   │  │
│  │                                                        │  │
│  │  昨天的会话                                           │  │
│  │  ├ 港股科技股筛选                                     │  │
│  │  └ 美股财报解读                                       │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

### 4.2 组件结构

```
views/agent/
├── AgentChat.vue              # 首页主容器
├── AgentMessageList.vue       # 对话消息列表
├── AgentMessageItem.vue       # 单条消息（支持 Markdown + 图表渲染）
├── AgentInputBar.vue          # 输入框 + 发送按钮 + 附件上传
├── AgentQuickActions.vue      # 快捷入口卡片
├── AgentSessionList.vue       # 历史会话侧边栏
├── AgentThinkingIndicator.vue # Agent 思考状态指示器
└── components/
    ├── MarkdownRenderer.vue   # Markdown 渲染（代码块 + 表格）
    ├── ChartRenderer.vue      # ECharts 图表渲染（Agent 输出中的图表）
    └── TableRenderer.vue      # 表格渲染（分析结果表格）
```

### 4.3 SSE 流式响应实现

前端使用 `fetch` + `ReadableStream` 解析 SSE 事件流：

```typescript
// composables/useAgentChat.ts
export function useAgentChat() {
  const messages = ref<AgentMessage[]>([])
  const isStreaming = ref(false)

  async function sendMessage(sessionId: string, content: string) {
    isStreaming.value = true

    // 添加用户消息
    messages.value.push({ role: 'user', content })

    const response = await fetch('/api/agent/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId, message: content })
    })

    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let assistantContent = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      const text = decoder.decode(value, { stream: true })
      const events = parseSSE(text)

      for (const event of events) {
        if (event.type === 'thinking') {
          // 显示思考状态
        } else if (event.type === 'content') {
          assistantContent += event.data
          // 实时更新最后一条 assistant 消息
          updateLastAssistantMessage(assistantContent)
        } else if (event.type === 'tool_call') {
          // 显示工具调用信息
        } else if (event.type === 'chart') {
          // 渲染 ECharts 图表
        }
      }
    }

    isStreaming.value = false
  }

  return { messages, isStreaming, sendMessage }
}
```

### 4.4 快捷入口卡片

6 个快捷入口，点击后自动填充预设 prompt：

| 入口 | 预设 Prompt |
|------|-------------|
| 行业研究 | "帮我分析当前A股最有潜力的行业板块，从政策扶持、资金流入、产业趋势三个维度评估" |
| 股票筛选 | "帮我筛选[板块名称]中的优质标的，关注基本面估值和护城河" |
| 个股分析 | "深入分析[股票代码]的基本面、技术面、资金面、消息面，给出综合评估" |
| 财报分析 | "解读这份财报，重点分析营收增长、盈利能力、现金流健康度"（触发文件上传） |
| 指标生成 | "帮我生成一个[描述指标逻辑]的量化指标" |
| 交易复盘 | "分析我上传的交割单，诊断我的行为偏差和决策模式"（触发文件上传） |

## 5. 系统设置 — LLM 配置

新增 LLM 配置页面，位于系统设置子菜单下：

```
┌── LLM 配置 ───────────────────────────────────────────┐
│                                                          │
│  当前提供商：[下拉选择：OpenAI / DeepSeek / Qwen / Ollama] │
│                                                          │
│  ┌── 提供商配置 ──────────────────────────────────┐     │
│  │                                                  │     │
│  │  API Key:    [输入框]                            │     │
│  │  Base URL:   [输入框]（可自定义，默认官方地址） │     │
│  │  模型:       [下拉选择可用模型]                  │     │
│  │                                                  │     │
│  │  [测试连接]                                      │     │
│  │                                                  │     │
│  │  连接状态：✓ 正常 / ✗ 连接失败                  │     │
│  │                                                  │     │
│  └──────────────────────────────────────────────────┘     │
│                                                          │
│  ┌── 推送通知配置 ────────────────────────────────┐     │
│  │                                                  │     │
│  │  企业微信 Webhook: [输入框]                      │     │
│  │  飞书 Webhook:    [输入框]                       │     │
│  │  钉钉 Webhook:    [输入框]                       │     │
│  │                                                  │     │
│  └──────────────────────────────────────────────────┘     │
│                                                          │
│  [保存配置]                                               │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

## 6. 策略与实盘页面改造

实盘页面改造为模拟交易管理页面：

### 6.1 改造要点

- 移除所有实盘交易/券商账户相关 UI
- 新增模拟策略创建流程（标的 + 指标 + 参数配置）
- 新增模拟策略运行状态展示（运行中/暂停/已停止）
- 新增推送通知配置 UI（创建策略时可选配置）
- 新增模拟交易统计面板（收益率、回撤、夏普比率、净值曲线）
- 新增模拟交割单明细查看
- 新增信号推送记录查看

### 6.2 组件结构

```
views/strategy/
├── SimStrategyList.vue        # 模拟策略列表
├── SimStrategyCreate.vue      # 创建模拟策略
├── SimStrategyDetail.vue      # 策略详情 + 统计面板
├── SimTradeList.vue           # 模拟交割单
├── SimPositionChart.vue       # 模拟净值曲线（ECharts）
├── NotificationConfig.vue     # 推送通知配置组件
└── SignalNotificationList.vue # 信号推送记录
```

## 7. 迁移执行步骤

### 步骤 1：Vue 3 + TS 基础设施

- 安装 Vue 3、Pinia、Vue Router 4、Ant Design Vue 4
- 配置 TypeScript（tsconfig.json）
- 创建新项目骨架（保持 Webpack 构建）
- 配置 vue-i18n v9

### 步骤 2：Agent 对话首页（全新开发）

- 开发 AgentChat.vue 及所有子组件
- 开发 SSE 流式通信
- 开发 Markdown + ECharts 渲染
- 开发历史会话管理

### 步骤 3：策略与实盘改造

- 改造为模拟交易管理页面
- 开发新的组件（SimStrategyCreate, SimStrategyDetail 等）

### 步骤 4：系统设置扩展

- 新增 LLM 配置页面
- 新增推送通知配置页面

### 步骤 5：现有页面迁移

- 指标 IDE → Vue 3 Composition API + TS
- 指标市场 → Vue 3 Composition API + TS
- 个人中心 → Vue 3 Composition API + TS
- 会员充值 → Vue 3 Composition API + TS

### 步骤 6：剥离加密货币页面

- 移除所有加密货币相关路由和组件
- 清理 Vuex/Pinia store 中的加密货币状态
- 清理 API service 中的加密货币接口

## 8. API 层适配

### 8.1 Axios service 重组

Axi Quant 现有 `src/api/` 下按业务域分模块。改造后：

```
api/
├── agent.ts        # 新增：Agent 对话 API（SSE 流式）
├── indicator.ts    # 保留：指标 CRUD + 回测
├── strategy.ts     # 改造：模拟策略 CRUD + 启停
├── simTrade.ts     # 新增：模拟交易查询
├── market.ts       # 改造：行情数据（去掉加密，新增 akshare/yfinance）
├── user.ts         # 保留：用户认证
├── subscription.ts # 保留：会员订阅
├── config.ts       # 新增：系统配置（LLM、推送通知）
└── dashboard.ts    # 改造：仪表盘数据（去掉加密）
```

### 8.2 Agent SSE API

```typescript
// api/agent.ts
export function sendAgentMessage(sessionId: string, message: string): Promise<Response> {
  return fetch('/api/agent/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message })
  })
}

export function getAgentSessions(): Promise<AgentSession[]> {
  return axios.get('/api/agent/sessions')
}

export function getAgentSessionMessages(sessionId: string): Promise<AgentMessage[]> {
  return axios.get(`/api/agent/sessions/${sessionId}/messages`)
}

export function createAgentSession(title?: string): Promise<AgentSession> {
  return axios.post('/api/agent/sessions', { title })
}
```

注意：Agent 对话消息流使用 `fetch`（支持 ReadableStream），其他 Agent API 使用 `axios`。