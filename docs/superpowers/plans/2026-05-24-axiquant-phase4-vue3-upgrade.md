# Phase 4: Vue 2 → Vue 3 Frontend Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Vue 2 frontend (QuantDinger-Vue) with a new Vue 3 + Vite + TypeScript project (AxiQuant-Vue3), migrating pages progressively and adding new Agent chat, sim trading, and LLM config pages.

**Architecture:** Fresh Vue 3 + Vite + Pinia + Vue Router 4 + Ant Design Vue 4 + TypeScript + vue-i18n 9 project. Port pages one by page from the old Vue 2 project. The old QuantDinger-Vue stays as reference but the new AxiQuant-Vue3 becomes the active frontend.

**Tech Stack:** Vue 3.5+, Vite 6, Pinia 2, Vue Router 4, Ant Design Vue 4, TypeScript 5, vue-i18n 9, ECharts, Markdown-it (for Agent chat rendering), marked + highlight.js

**Prerequisite:** Phase 1A + 1B + Phase 2 + Phase 3 complete on branch `feat/phase1a-duckdb-migration`.

---

## Task 1: Create Vue 3 + Vite + TS Project Skeleton

**Files:**
- Create: `AxiQuant-Vue3/` — entire new project directory

- [ ] **Step 1: Scaffold Vue 3 project with Vite**

```bash
cd /Users/ericlee/workspace/QuantDinger
npm create vite@latest AxiQuant-Vue3 -- --template vue-ts
cd AxiQuant-Vue3
pnpm install
```

- [ ] **Step 2: Install core dependencies**

```bash
cd AxiQuant-Vue3
pnpm add vue-router@4 pinia@2 ant-design-vue@4 vue-i18n@9 @ant-design/icons-vue echarts axios dayjs crypto-js marked highlight.js
pnpm add -D @types/crypto-js unplugin-vue-components unplugin-auto-import less
```

- [ ] **Step 3: Configure vite.config.ts for Ant Design Vue auto-import + less**

```typescript
// vite.config.ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import Components from 'unplugin-vue-components/vite'
import { AntDesignVueResolver } from 'unplugin-vue-components/resolvers'
import path from 'path'

export default defineConfig({
  plugins: [
    vue(),
    Components({
      resolvers: [AntDesignVueResolver()],
    }),
  ],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  css: {
    preprocessorOptions: {
      less: {
        javascriptEnabled: true,
      },
    },
  },
  server: {
    port: 8889,
    proxy: {
      '/api': {
        target: 'http://localhost:5000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 4: Set up TypeScript config**

Update `tsconfig.json` to include path alias and strict mode:

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "strict": true,
    "jsx": "preserve",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "esModuleInterop": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "skipLibCheck": true,
    "noEmit": true,
    "paths": {
      "@/*": ["./src/*"]
    },
    "baseUrl": "."
  },
  "include": ["src/**/*.ts", "src/**/*.d.ts", "src/**/*.tsx", "src/**/*.vue"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

- [ ] **Step 5: Create directory structure**

```bash
cd AxiQuant-Vue3/src
mkdir -p api composables layouts router store locales/lang views/agent views/strategy views/settings views/indicator-ide views/indicator-community views/profile views/billing views/user views/exception components/common types
```

- [ ] **Step 6: Set up vue-i18n 9**

Create `src/locales/index.ts`:

```typescript
import { createI18n } from 'vue-i18n'
import zhCN from './lang/zh-CN'

const i18n = createI18n({
  legacy: false,
  locale: 'zh-CN',
  fallbackLocale: 'zh-CN',
  messages: { 'zh-CN': zhCN },
})

export default i18n
```

Create `src/locales/lang/zh-CN.ts` — port common keys from old frontend:

```typescript
export default {
  common: {
    confirm: '确定',
    cancel: '取消',
    save: '保存',
    delete: '删除',
    edit: '编辑',
    add: '添加',
    close: '关闭',
    loading: '加载中...',
    noData: '暂无数据',
    copy: '复制',
    copySuccess: '复制成功',
  },
  menu: {
    home: '首页',
    agentChat: 'Agent 对话',
    indicatorCommunity: '指标市场',
    indicatorIde: '指标 IDE',
    simStrategy: '模拟策略',
    settings: '系统设置',
    profile: '个人中心',
    billing: '会员充值',
  },
  agent: {
    title: 'Axi Quant Agent',
    inputPlaceholder: '输入消息...',
    send: '发送',
    newSession: '新建对话',
    thinking: '正在思考...',
    quickActions: {
      industryResearch: '行业研究',
      stockScreening: '股票筛选',
      stockAnalysis: '个股分析',
      financialAnalysis: '财报分析',
      indicatorGen: '指标生成',
      tradeReview: '交易复盘',
    },
  },
  sim: {
    title: '模拟策略管理',
    createStrategy: '创建模拟策略',
    strategyName: '策略名称',
    symbol: '标的代码',
    exchange: '交易所',
    initialCapital: '初始资金',
    positionRatio: '仓位比例',
    stopLoss: '止损比例',
    timeframe: '时间周期',
    status: '状态',
    running: '运行中',
    paused: '已暂停',
    stopped: '已停止',
    start: '启动',
    stop: '停止',
    delete: '删除',
    stats: '统计',
    cumulativeReturn: '累计收益率',
    maxDrawdown: '最大回撤',
    sharpeRatio: '夏普比率',
    totalTrades: '总交易次数',
    trades: '交割单',
    snapshots: '净值曲线',
  },
  settings: {
    title: '系统设置',
    llmConfig: 'LLM 配置',
    llmProvider: 'LLM 提供商',
    apiKey: 'API Key',
    baseUrl: 'Base URL',
    model: '模型',
    testConnection: '测试连接',
    connectionOk: '连接正常',
    connectionFailed: '连接失败',
    saveConfig: '保存配置',
    notificationConfig: '推送通知配置',
    wechatWebhook: '企业微信 Webhook',
    feishuWebhook: '飞书 Webhook',
    dingdingWebhook: '钉钉 Webhook',
  },
}
```

- [ ] **Step 7: Set up Pinia store**

Create `src/store/index.ts`:

```typescript
import { createPinia } from 'pinia'

const pinia = createPinia()
export default pinia
```

Create `src/store/user.ts`:

```typescript
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const userInfo = ref<Record<string, any>>({})
  const permissions = ref<string[]>([])

  function setToken(newToken: string) {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  function clearToken() {
    token.value = ''
    localStorage.removeItem('token')
  }

  return { token, userInfo, permissions, setToken, clearToken }
})
```

- [ ] **Step 8: Set up Vue Router 4**

Create `src/router/index.ts`:

```typescript
import { createRouter, createWebHashHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import BasicLayout from '@/layouts/BasicLayout.vue'
import UserLayout from '@/layouts/UserLayout.vue'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: BasicLayout,
    redirect: '/agent',
    children: [
      {
        path: '/agent',
        name: 'AgentChat',
        component: () => import('@/views/agent/AgentChat.vue'),
        meta: { title: 'menu.agentChat', icon: 'message' },
      },
      {
        path: '/indicator-community',
        name: 'IndicatorCommunity',
        component: () => import('@/views/indicator-community/Index.vue'),
        meta: { title: 'menu.indicatorCommunity', icon: 'shop' },
      },
      {
        path: '/indicator-ide',
        name: 'IndicatorIDE',
        component: () => import('@/views/indicator-ide/Index.vue'),
        meta: { title: 'menu.indicatorIde', icon: 'code' },
      },
      {
        path: '/sim-strategy',
        name: 'SimStrategy',
        component: () => import('@/views/strategy/SimStrategyList.vue'),
        meta: { title: 'menu.simStrategy', icon: 'deployment-unit' },
      },
      {
        path: '/settings',
        name: 'Settings',
        component: () => import('@/views/settings/Index.vue'),
        meta: { title: 'menu.settings', icon: 'setting' },
      },
      {
        path: '/profile',
        name: 'Profile',
        component: () => import('@/views/profile/Index.vue'),
        meta: { title: 'menu.profile', icon: 'user' },
      },
    ],
  },
  {
    path: '/user',
    component: UserLayout,
    redirect: '/user/login',
    children: [
      {
        path: 'login',
        name: 'Login',
        component: () => import('@/views/user/Login.vue'),
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/exception/404.vue'),
  },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

// Auth guard
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.name !== 'Login' && !token) {
    next({ name: 'Login' })
  } else {
    next()
  }
})

export default router
```

- [ ] **Step 9: Create basic layout components**

Create `src/layouts/BasicLayout.vue` — a minimal Ant Design Vue 4 layout with sidebar navigation:

```vue
<template>
  <a-layout style="min-height: 100vh">
    <a-layout-sider :width="220" theme="dark">
      <div class="logo">Axi Quant</div>
      <a-menu theme="dark" mode="inline" :selected-keys="[currentRoute]">
        <a-menu-item key="/agent" @click="navigate('/agent')">
          <template #icon><message-outlined /></template>
          {{ t('menu.agentChat') }}
        </a-menu-item>
        <a-menu-item key="/sim-strategy" @click="navigate('/sim-strategy')">
          <template #icon><deployment-unit-outlined /></template>
          {{ t('menu.simStrategy') }}
        </a-menu-item>
        <a-menu-item key="/indicator-community" @click="navigate('/indicator-community')">
          <template #icon><shop-outlined /></template>
          {{ t('menu.indicatorCommunity') }}
        </a-menu-item>
        <a-menu-item key="/indicator-ide" @click="navigate('/indicator-ide')">
          <template #icon><code-outlined /></template>
          {{ t('menu.indicatorIde') }}
        </a-menu-item>
        <a-menu-item key="/settings" @click="navigate('/settings')">
          <template #icon><setting-outlined /></template>
          {{ t('menu.settings') }}
        </a-menu-item>
      </a-menu>
    </a-layout-sider>
    <a-layout>
      <a-layout-header style="background: #fff; padding: 0 16px; display: flex; align-items: center; justify-content: space-between;">
        <span>{{ t(currentTitle) }}</span>
        <a-space>
          <a-dropdown>
            <a-button type="text">{{ t('menu.profile') }}</a-button>
            <template #overlay>
              <a-menu>
                <a-menu-item @click="navigate('/profile')">{{ t('menu.profile') }}</a-menu-item>
                <a-menu-item @click="logout">{{ t('common.cancel') }}</a-menu-item>
              </a-menu>
            </template>
          </a-dropdown>
        </a-space>
      </a-layout-header>
      <a-layout-content style="margin: 16px">
        <router-view />
      </a-layout-content>
    </a-layout>
  </a-layout>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '@/store/user'
import {
  MessageOutlined,
  DeploymentUnitOutlined,
  ShopOutlined,
  CodeOutlined,
  SettingOutlined,
} from '@ant-design/icons-vue'

const router = useRouter()
const route = useRoute()
const { t } = useI18n()
const userStore = useUserStore()

const currentRoute = computed(() => route.path)
const currentTitle = computed(() => route.meta.title as string || 'menu.home')

function navigate(path: string) {
  router.push(path)
}

function logout() {
  userStore.clearToken()
  router.push('/user/login')
}
</script>

<style scoped>
.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
  font-weight: bold;
}
</style>
```

Create `src/layouts/UserLayout.vue` — minimal login layout:

```vue
<template>
  <div style="min-height: 100vh; display: flex; align-items: center; justify-content: center; background: #f0f2f5;">
    <router-view />
  </div>
</template>
```

- [ ] **Step 10: Create API service layer**

Create `src/api/request.ts` — Axios instance with auth interceptor:

```typescript
import axios from 'axios'
import type { AxiosInstance, InternalAxiosRequestConfig, AxiosResponse } from 'axios'

const request: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

request.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

request.interceptors.response.use(
  (response: AxiosResponse) => response.data,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.hash = '#/user/login'
    }
    return Promise.reject(error)
  }
)

export default request
```

Create `src/api/auth.ts`:

```typescript
import request from './request'

export function login(data: { username: string; password: string }) {
  return request.post('/auth/login', data)
}

export function getInfo() {
  return request.get('/auth/info')
}

export function logout() {
  return request.post('/auth/logout')
}
```

Create `src/api/agent.ts`:

```typescript
import request from './request'

export function createSession(data?: Record<string, any>) {
  return request.post('/agent/sessions', data)
}

export function listSessions() {
  return request.get('/agent/sessions')
}

export function deleteSession(id: number) {
  return request.delete(`/agent/sessions/${id}`)
}

export function listModels() {
  return request.get('/agent/models')
}

export function chatStream(sessionId: number, message: string) {
  // SSE — use fetch directly, not Axios
  return fetch('/api/agent/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${localStorage.getItem('token')}`,
    },
    body: JSON.stringify({ session_id: sessionId, message }),
  })
}
```

Create `src/api/simStrategy.ts`:

```typescript
import request from './request'

export function listSimStrategies(userId: number = 1) {
  return request.get('/sim-trading/sim-strategies', { params: { user_id: userId } })
}

export function createSimStrategy(data: Record<string, any>) {
  return request.post('/sim-trading/sim-strategies', data)
}

export function getSimStrategy(id: number) {
  return request.get(`/sim-trading/sim-strategies/${id}`)
}

export function deleteSimStrategy(id: number) {
  return request.delete(`/sim-trading/sim-strategies/${id}`)
}

export function startSimStrategy(id: number) {
  return request.post(`/sim-trading/sim-strategies/${id}/start`)
}

export function stopSimStrategy(id: number) {
  return request.post(`/sim-trading/sim-strategies/${id}/stop`)
}

export function listSimTrades(id: number, limit: number = 100) {
  return request.get(`/sim-trading/sim-strategies/${id}/trades`, { params: { limit } })
}

export function listSnapshots(id: number) {
  return request.get(`/sim-trading/sim-strategies/${id}/snapshots`)
}

export function getSimStats(id: number) {
  return request.get(`/sim-trading/sim-strategies/${id}/stats`)
}
```

Create `src/api/settings.ts`:

```typescript
import request from './request'

export function getLLMConfig() {
  return request.get('/settings/llm-config')
}

export function saveLLMConfig(data: Record<string, any>) {
  return request.post('/settings/llm-config', data)
}

export function testLLMConnection(data: Record<string, any>) {
  return request.post('/settings/llm-test', data)
}
```

- [ ] **Step 11: Update main.ts to wire everything together**

```typescript
import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import pinia from './store'
import i18n from './locales'
import 'ant-design-vue/dist/reset.css'

const app = createApp(App)
app.use(router)
app.use(pinia)
app.use(i18n)
app.mount('#app')
```

- [ ] **Step 12: Create placeholder page stubs**

Create minimal placeholder `.vue` files for each route (Login, 404, Profile, IndicatorCommunity, IndicatorIDE) — just enough to render:

- `src/views/user/Login.vue` — basic login form with username/password
- `src/views/exception/404.vue` — simple 404 page
- `src/views/profile/Index.vue` — placeholder with "个人中心"
- `src/views/indicator-community/Index.vue` — placeholder with "指标市场"
- `src/views/indicator-ide/Index.vue` — placeholder with "指标 IDE"

- [ ] **Step 13: Verify dev server starts**

```bash
cd AxiQuant-Vue3 && pnpm dev
```

Expected: Dev server starts on port 8889, login page renders

- [ ] **Step 14: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add AxiQuant-Vue3/ && git commit -m "feat: create Vue 3 + Vite + TS project skeleton (AxiQuant-Vue3)"
```

---

## Task 2: Agent Chat Page — Core UI + SSE Streaming

**Files:**
- Create: `AxiQuant-Vue3/src/views/agent/AgentChat.vue`
- Create: `AxiQuant-Vue3/src/views/agent/AgentMessageList.vue`
- Create: `AxiQuant-Vue3/src/views/agent/AgentMessageItem.vue`
- Create: `AxiQuant-Vue3/src/views/agent/AgentInputBar.vue`
- Create: `AxiQuant-Vue3/src/views/agent/AgentQuickActions.vue`
- Create: `AxiQuant-Vue3/src/views/agent/AgentSessionList.vue`
- Create: `AxiQuant-Vue3/src/views/agent/AgentThinkingIndicator.vue`
- Create: `AxiQuant-Vue3/src/composables/useAgentChat.ts`
- Create: `AxiQuant-Vue3/src/components/common/MarkdownRenderer.vue`

- [ ] **Step 1: Create useAgentChat composable**

`AxiQuant-Vue3/src/composables/useAgentChat.ts`:

```typescript
import { ref, reactive } from 'vue'
import { chatStream, createSession, listSessions, deleteSession } from '@/api/agent'

export interface AgentMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
  isStreaming?: boolean
}

export interface AgentSession {
  id: number
  title: string
  created_at: string
}

export function useAgentChat() {
  const messages = ref<AgentMessage[]>([])
  const sessions = ref<AgentSession[]>([])
  const currentSessionId = ref<number>(0)
  const isStreaming = ref(false)

  async function loadSessions() {
    const res = await listSessions()
    if (res.code === 1) {
      sessions.value = res.data || []
    }
  }

  async function newSession(title?: string) {
    const res = await createSession({ title: title || '新对话' })
    if (res.code === 1) {
      currentSessionId.value = res.data.id
      messages.value = []
      await loadSessions()
    }
  }

  async function switchSession(sessionId: number) {
    currentSessionId.value = sessionId
    // Load messages for this session (future: API endpoint)
    messages.value = []
  }

  async function removeSession(sessionId: number) {
    await deleteSession(sessionId)
    await loadSessions()
    if (currentSessionId.value === sessionId) {
      currentSessionId.value = 0
      messages.value = []
    }
  }

  async function sendMessage(content: string) {
    if (!currentSessionId.value) {
      await newSession()
    }
    if (!currentSessionId.value) return

    // Add user message
    messages.value.push({
      id: `user-${Date.now()}`,
      role: 'user',
      content,
      timestamp: new Date().toISOString(),
    })

    // Add assistant placeholder
    const assistantId = `assistant-${Date.now()}`
    messages.value.push({
      id: assistantId,
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
      isStreaming: true,
    })

    isStreaming.value = true

    try {
      const response = await chatStream(currentSessionId.value, content)
      if (!response.body) throw new Error('No response body')

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let assistantContent = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const text = decoder.decode(value, { stream: true })
        // Parse SSE events: lines starting with "data: "
        const lines = text.split('\n')
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6)
            if (data === '[DONE]') continue
            try {
              const event = JSON.parse(data)
              if (event.type === 'content' || event.type === 'response') {
                assistantContent += event.data || ''
                // Update the streaming message
                const msg = messages.value.find(m => m.id === assistantId)
                if (msg) msg.content = assistantContent
              } else if (event.type === 'tool_call') {
                assistantContent += `\n\n🔧 **调用工具: ${event.tool_name}**\n`
                const msg = messages.value.find(m => m.id === assistantId)
                if (msg) msg.content = assistantContent
              }
            } catch {
              // Non-JSON data, append as plain text
              assistantContent += data
              const msg = messages.value.find(m => m.id === assistantId)
              if (msg) msg.content = assistantContent
            }
          }
        }
      }

      // Mark streaming complete
      const msg = messages.value.find(m => m.id === assistantId)
      if (msg) msg.isStreaming = false
    } catch (error) {
      const msg = messages.value.find(m => m.id === assistantId)
      if (msg) {
        msg.content = '发送失败，请重试'
        msg.isStreaming = false
      }
    }

    isStreaming.value = false
  }

  function clearMessages() {
    messages.value = []
  }

  return {
    messages, sessions, currentSessionId, isStreaming,
    loadSessions, newSession, switchSession, removeSession,
    sendMessage, clearMessages,
  }
}
```

- [ ] **Step 2: Create MarkdownRenderer.vue**

`AxiQuant-Vue3/src/components/common/MarkdownRenderer.vue`:

```vue
<template>
  <div class="markdown-content" v-html="renderedContent" />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { marked } from 'marked'
import hljs from 'highlight.js'

marked.setOptions({
  highlight(code: string, lang: string) {
    if (lang && hljs.getLanguage(lang)) {
      return hljs.highlight(code, { language: lang }).value
    }
    return hljs.highlightAuto(code).value
  },
  breaks: true,
  gfm: true,
})

const props = defineProps<{ content: string }>()

const renderedContent = computed(() => {
  try {
    return marked.parse(props.content || '')
  } catch {
    return props.content
  }
})
</script>

<style scoped>
.markdown-content {
  line-height: 1.6;
}
.markdown-content :deep(pre) {
  background: #f5f5f5;
  padding: 12px;
  border-radius: 4px;
  overflow-x: auto;
}
.markdown-content :deep(code) {
  font-family: 'Menlo', 'Monaco', monospace;
  font-size: 13px;
}
.markdown-content :deep(table) {
  border-collapse: collapse;
  width: 100%;
}
.markdown-content :deep(th),
.markdown-content :deep(td) {
  border: 1px solid #ddd;
  padding: 8px;
}
</style>
```

- [ ] **Step 3: Create AgentMessageItem.vue**

```vue
<template>
  <div :class="['message-item', message.role]">
    <div class="message-avatar">
      <a-avatar v-if="message.role === 'user'" :size="32">U</a-avatar>
      <a-avatar v-else :size="32" style="background: #1890ff">AI</a-avatar>
    </div>
    <div class="message-body">
      <MarkdownRenderer v-if="message.role === 'assistant'" :content="message.content" />
      <p v-else>{{ message.content }}</p>
      <AgentThinkingIndicator v-if="message.isStreaming && !message.content" />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { AgentMessage } from '@/composables/useAgentChat'
import MarkdownRenderer from '@/components/common/MarkdownRenderer.vue'
import AgentThinkingIndicator from './AgentThinkingIndicator.vue'

defineProps<{ message: AgentMessage }>()
</script>

<style scoped>
.message-item { display: flex; gap: 12px; margin-bottom: 16px; padding: 12px; }
.message-item.user { background: #f0f2f5; }
.message-item.assistant { background: #fff; }
.message-body { flex: 1; min-width: 0; }
</style>
```

- [ ] **Step 4: Create AgentThinkingIndicator.vue**

```vue
<template>
  <div class="thinking-indicator">
    <a-spin size="small" />
    <span>{{ t('agent.thinking') }}</span>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
const { t } = useI18n()
</script>

<style scoped>
.thinking-indicator { display: flex; align-items: center; gap: 8px; color: #999; }
</style>
```

- [ ] **Step 5: Create AgentInputBar.vue**

```vue
<template>
  <div class="input-bar">
    <a-textarea
      v-model:value="inputText"
      :placeholder="t('agent.inputPlaceholder')"
      :auto-size="{ minRows: 1, maxRows: 4 }"
      @press-enter="handleSend"
    />
    <a-button type="primary" :disabled="!inputText.trim() || isStreaming" @click="handleSend">
      {{ t('agent.send') }}
    </a-button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{ isStreaming: boolean }>()
const emit = defineEmits<{ send: [content: string] }>()
const { t } = useI18n()
const inputText = ref('')

function handleSend(e?: KeyboardEvent) {
  if (e && e.shiftKey) return // Shift+Enter = newline
  if (!inputText.value.trim() || props.isStreaming) return
  emit('send', inputText.value.trim())
  inputText.value = ''
}
</script>

<style scoped>
.input-bar { display: flex; gap: 8px; padding: 12px; background: #fff; border-top: 1px solid #f0f0f0; }
</style>
```

- [ ] **Step 6: Create AgentQuickActions.vue**

```vue
<template>
  <div class="quick-actions" v-if="messages.length === 0">
    <a-card hoverable @click="sendPrompt('industryResearch')">
      <template #title>{{ t('agent.quickActions.industryResearch') }}</template>
    </a-card>
    <a-card hoverable @click="sendPrompt('stockScreening')">
      <template #title>{{ t('agent.quickActions.stockScreening') }}</template>
    </a-card>
    <a-card hoverable @click="sendPrompt('stockAnalysis')">
      <template #title>{{ t('agent.quickActions.stockAnalysis') }}</template>
    </a-card>
    <a-card hoverable @click="sendPrompt('financialAnalysis')">
      <template #title>{{ t('agent.quickActions.financialAnalysis') }}</template>
    </a-card>
    <a-card hoverable @click="sendPrompt('indicatorGen')">
      <template #title>{{ t('agent.quickActions.indicatorGen') }}</template>
    </a-card>
    <a-card hoverable @click="sendPrompt('tradeReview')">
      <template #title>{{ t('agent.quickActions.tradeReview') }}</template>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const props = defineProps<{ messages: any[] }>()
const emit = defineEmits<{ send: [content: string] }>()
const { t } = useI18n()

const prompts: Record<string, string> = {
  industryResearch: '帮我分析当前A股最有潜力的行业板块，从政策扶持、资金流入、产业趋势三个维度评估',
  stockScreening: '帮我筛选当前板块中的优质标的，关注基本面估值和护城河',
  stockAnalysis: '深入分析一只股票的基本面、技术面、资金面、消息面，给出综合评估',
  financialAnalysis: '解读这份财报，重点分析营收增长、盈利能力、现金流健康度',
  indicatorGen: '帮我生成一个量化指标',
  tradeReview: '分析我的交易记录，诊断我的行为偏差和决策模式',
}

function sendPrompt(key: string) {
  emit('send', prompts[key] || key)
}
</script>

<style scoped>
.quick-actions { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; padding: 16px; }
</style>
```

- [ ] **Step 7: Create AgentSessionList.vue**

```vue
<template>
  <div class="session-list">
    <div class="session-header">
      <h4>{{ t('agent.title') }}</h4>
      <a-button type="primary" size="small" @click="emit('newSession')">{{ t('agent.newSession') }}</a-button>
    </div>
    <a-list :data-source="sessions" size="small">
      <template #renderItem="{ item }">
        <a-list-item
          :class="{ active: item.id === currentSessionId }"
          @click="emit('switchSession', item.id)"
        >
          <a-list-item-meta :title="item.title || `对话 #${item.id}`" :description="item.created_at" />
          <template #actions>
            <a-button type="text" size="small" danger @click.stop="emit('removeSession', item.id)">
              <template #icon><delete-outlined /></template>
            </a-button>
          </template>
        </a-list-item>
      </template>
    </a-list>
  </div>
</template>

<script setup lang="ts">
import { DeleteOutlined } from '@ant-design/icons-vue'
import { useI18n } from 'vue-i18n'
import type { AgentSession } from '@/composables/useAgentChat'

defineProps<{ sessions: AgentSession[]; currentSessionId: number }>()
const emit = defineEmits<{
  newSession: []
  switchSession: [id: number]
  removeSession: [id: number]
}>()
const { t } = useI18n()
</script>

<style scoped>
.session-list { height: 100%; border-right: 1px solid #f0f0f0; padding: 12px; }
.session-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.active { background: #e6f7ff; }
</style>
```

- [ ] **Step 8: Create AgentMessageList.vue**

```vue
<template>
  <div class="message-list" ref="scrollContainer">
    <AgentMessageItem v-for="msg in messages" :key="msg.id" :message="msg" />
    <div v-if="messages.length === 0" class="empty-state">
      <AgentQuickActions :messages="messages" @send="emit('send')" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import type { AgentMessage } from '@/composables/useAgentChat'
import AgentMessageItem from './AgentMessageItem.vue'
import AgentQuickActions from './AgentQuickActions.vue'

const props = defineProps<{ messages: AgentMessage[] }>()
const emit = defineEmits<{ send: [content: string] }>()
const scrollContainer = ref<HTMLDivElement>()

watch(() => props.messages.length, async () => {
  await nextTick()
  if (scrollContainer.value) {
    scrollContainer.value.scrollTop = scrollContainer.value.scrollHeight
  }
})
</script>

<style scoped>
.message-list { flex: 1; overflow-y: auto; padding: 16px; }
.empty-state { display: flex; align-items: center; justify-content: center; height: 100%; }
</style>
```

- [ ] **Step 9: Create AgentChat.vue — main page container**

```vue
<template>
  <div class="agent-chat">
    <AgentSessionList
      :sessions="sessions"
      :current-session-id="currentSessionId"
      @new-session="newSession"
      @switch-session="switchSession"
      @remove-session="removeSession"
    />
    <div class="chat-main">
      <AgentMessageList :messages="messages" @send="sendMessage" />
      <AgentInputBar :is-streaming="isStreaming" @send="sendMessage" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useAgentChat } from '@/composables/useAgentChat'
import AgentSessionList from './AgentSessionList.vue'
import AgentMessageList from './AgentMessageList.vue'
import AgentInputBar from './AgentInputBar.vue'

const {
  messages, sessions, currentSessionId, isStreaming,
  loadSessions, newSession, switchSession, removeSession, sendMessage,
} = useAgentChat()

onMounted(() => {
  loadSessions()
})
</script>

<style scoped>
.agent-chat { display: flex; height: calc(100vh - 64px - 32px); background: #fff; }
.chat-main { flex: 1; display: flex; flex-direction: column; }
</style>
```

- [ ] **Step 10: Verify dev server renders Agent chat**

```bash
cd AxiQuant-Vue3 && pnpm dev
```

Expected: Agent chat page renders with session list, message area, input bar, quick actions

- [ ] **Step 11: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add AxiQuant-Vue3/ && git commit -m "feat: add Agent chat page with SSE streaming + Markdown rendering"
```

---

## Task 3: Login Page + Auth Flow

**Files:**
- Modify: `AxiQuant-Vue3/src/views/user/Login.vue`
- Modify: `AxiQuant-Vue3/src/store/user.ts`
- Modify: `AxiQuant-Vue3/src/api/auth.ts`

- [ ] **Step 1: Create Login.vue with full auth flow**

```vue
<template>
  <div class="login-container">
    <a-card :title="t('menu.home')" style="width: 400px">
      <a-form :model="form" @finish="handleLogin">
        <a-form-item :label="t('settings.username') || '用户名'" name="username">
          <a-input v-model:value="form.username" />
        </a-form-item>
        <a-form-item :label="t('settings.password') || '密码'" name="password">
          <a-input-password v-model:value="form.password" />
        </a-form-item>
        <a-button type="primary" html-type="submit" :loading="loading" block>
          {{ t('common.confirm') }}
        </a-button>
      </a-form>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '@/store/user'
import { login, getInfo } from '@/api/auth'
import { message } from 'ant-design-vue'

const router = useRouter()
const { t } = useI18n()
const userStore = useUserStore()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

async function handleLogin() {
  loading.value = true
  try {
    const res = await login(form)
    if (res.code === 1 && res.data?.token) {
      userStore.setToken(res.data.token)
      const info = await getInfo()
      if (info.code === 1) {
        userStore.userInfo = info.data
        userStore.permissions = info.data?.permissions || []
      }
      router.push('/agent')
    } else {
      message.error(res.msg || '登录失败')
    }
  } catch (e: any) {
    message.error(e.message || '登录失败')
  }
  loading.value = false
}
</script>

<style scoped>
.login-container { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: #f0f2f5; }
</style>
```

- [ ] **Step 2: Verify login flow works with backend**

```bash
cd AxiQuant-Vue3 && pnpm dev
```

- [ ] **Step 3: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add AxiQuant-Vue3/ && git commit -m "feat: add Login page with auth flow"
```

---

## Task 4: Sim Trading Strategy Pages

**Files:**
- Create: `AxiQuant-Vue3/src/views/strategy/SimStrategyList.vue`
- Create: `AxiQuant-Vue3/src/views/strategy/SimStrategyCreate.vue`
- Create: `AxiQuant-Vue3/src/views/strategy/SimStrategyDetail.vue`
- Create: `AxiQuant-Vue3/src/views/strategy/SimPositionChart.vue`

- [ ] **Step 1: Create SimStrategyList.vue**

List page showing all sim strategies with status badges, start/stop/delete actions.

- [ ] **Step 2: Create SimStrategyCreate.vue**

Form with strategy_name, symbol, exchange, initial_capital, position_ratio, stop_loss_pct, timeframe.

- [ ] **Step 3: Create SimStrategyDetail.vue**

Detail page with stats panel (cumulative return, max drawdown, Sharpe ratio), trade list, and position chart.

- [ ] **Step 4: Create SimPositionChart.vue**

ECharts line chart rendering daily snapshots (total_value over time).

- [ ] **Step 5: Update router to add sim strategy detail route**

Add routes for `/sim-strategy/create` and `/sim-strategy/:id`.

- [ ] **Step 6: Verify sim strategy pages render**

```bash
cd AxiQuant-Vue3 && pnpm dev
```

- [ ] **Step 7: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add AxiQuant-Vue3/ && git commit -m "feat: add sim trading strategy pages (list, create, detail, chart)"
```

---

## Task 5: Settings Page — LLM Config + Notification Config

**Files:**
- Create: `AxiQuant-Vue3/src/views/settings/Index.vue`
- Create: `AxiQuant-Vue3/src/views/settings/LLMConfig.vue`
- Create: `AxiQuant-Vue3/src/views/settings/NotificationConfig.vue`

- [ ] **Step 1: Create settings Index.vue with tabs**

Settings page with 2 tabs: LLM Config and Notification Config.

- [ ] **Step 2: Create LLMConfig.vue**

Provider dropdown (OpenAI/DeepSeek/Qwen/Ollama), API key input, base URL, model dropdown, test connection button, save button.

- [ ] **Step 3: Create NotificationConfig.vue**

Three webhook URL inputs (WeChat/Feishu/DingDing), save button.

- [ ] **Step 4: Verify settings pages render**

- [ ] **Step 5: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add AxiQuant-Vue3/ && git commit -m "feat: add Settings page with LLM config + notification config"
```

---

## Task 6: Docker Integration + Build Verification

**Files:**
- Modify: `docker-compose.yml` — switch frontend from QuantDinger-Vue to AxiQuant-Vue3
- Modify: `docker-compose.ghcr.yml` — update frontend build
- Create: `AxiQuant-Vue3/nginx.conf` — production nginx config

- [ ] **Step 1: Create nginx.conf for production**

```nginx
server {
    listen 8888;
    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

- [ ] **Step 2: Add Dockerfile to AxiQuant-Vue3**

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN corepack enable pnpm && pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 8888
```

- [ ] **Step 3: Update docker-compose.yml to build AxiQuant-Vue3**

Replace the frontend build context from `./QuantDinger-Vue` to `./AxiQuant-Vue3`.

- [ ] **Step 4: Verify Docker build succeeds**

```bash
docker compose build frontend
```

- [ ] **Step 5: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add AxiQuant-Vue3/ docker-compose.yml docker-compose.ghcr.yml && git commit -m "feat: add Docker integration for AxiQuant-Vue3 frontend"
```

---

## Task 7: i18n — Port Remaining Languages

**Files:**
- Create: `AxiQuant-Vue3/src/locales/lang/en-US.ts`
- Create: 8 more locale files (ja-JP, ko-KR, de-DE, fr-FR, ar-SA, th-TH, vi-VN, zh-TW)

- [ ] **Step 1: Create en-US.ts base**

Port key structure from zh-CN.ts, translate all values to English.

- [ ] **Step 2: Create remaining locale files**

Copy en-US.ts as base for each locale, translate AI-assisted (or leave as English placeholder for now).

- [ ] **Step 3: Register all locales in locales/index.ts**

- [ ] **Step 4: Commit**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add AxiQuant-Vue3/src/locales/ && git commit -m "feat: add i18n locales for all 10 languages"
```

---

## Task 8: Final Verification + Cleanup

- [ ] **Step 1: Verify full stack works end-to-end**

```bash
docker compose up -d --build
```

Open browser, verify: login, agent chat, sim strategy CRUD, settings, indicator pages.

- [ ] **Step 2: Verify backend tests still pass**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v
```

- [ ] **Step 3: Check for any remaining crypto/broker references in new frontend**

```bash
grep -rn "crypto\|binance\|okx\|bybit\|exchange\|broker" AxiQuant-Vue3/src/ || echo "Clean"
```

- [ ] **Step 4: Update docker-compose.yml and CLAUDE.md to reference AxiQuant-Vue3**

- [ ] **Step 5: Commit any final cleanup**

```bash
cd /Users/ericlee/workspace/QuantDinger && git add -A && git commit -m "chore: Phase 4 final verification and cleanup"
```