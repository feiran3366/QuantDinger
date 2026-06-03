import request from './request'

interface LLMConfig {
  provider: string
  model: string
  api_key: string
  base_url: string
  temperature: number
  max_tokens: number
}

interface TestConnectionResult {
  success: boolean
  message: string
  model_info?: {
    id: string
    name: string
  }
}

interface NotificationConfig {
  wechat_webhook: string
  feishu_webhook: string
  dingding_webhook: string
}

// Frontend uses short keys (provider, model, api_key, base_url)
// Backend uses prefixed keys (llm_provider, llm_model, llm_api_key, llm_base_url)
const KEY_MAP: Record<string, string> = {
  provider: 'llm_provider',
  model: 'llm_model',
  api_key: 'llm_api_key',
  base_url: 'llm_base_url',
}

const KEY_MAP_INV: Record<string, string> = Object.fromEntries(
  Object.entries(KEY_MAP).map(([k, v]) => [v, k])
)

function toBackendKeys(frontend: LLMConfig): Record<string, string> {
  const out: Record<string, string> = {}
  for (const [fk, bk] of Object.entries(KEY_MAP)) {
    const val = frontend[fk as keyof LLMConfig]
    if (val !== undefined && val !== '') {
      out[bk] = String(val)
    }
  }
  return out
}

function toFrontendKeys(backend: Record<string, string>): LLMConfig {
  const out: Partial<LLMConfig> = {}
  for (const [bk, fk] of Object.entries(KEY_MAP_INV)) {
    if (backend[bk] !== undefined) {
      (out as any)[fk] = backend[bk]
    }
  }
  return {
    provider: out.provider ?? '',
    model: out.model ?? '',
    api_key: out.api_key ?? '',
    base_url: out.base_url ?? '',
    temperature: 0.7,
    max_tokens: 4096,
  }
}

export function getLLMConfig(): Promise<LLMConfig> {
  return request.get('/settings/llm-config').then((data: any) => toFrontendKeys(data)) as Promise<LLMConfig>
}

export function saveLLMConfig(config: LLMConfig): Promise<void> {
  return request.post('/settings/llm-config', toBackendKeys(config)) as Promise<void>
}

export function testLLMConnection(config: LLMConfig): Promise<TestConnectionResult> {
  return request.post('/settings/llm-test', toBackendKeys(config)) as Promise<TestConnectionResult>
}

export function getNotificationConfig(): Promise<NotificationConfig> {
  return request.get('/settings/notification') as Promise<NotificationConfig>
}

export function saveNotificationConfig(config: NotificationConfig): Promise<void> {
  return request.post('/settings/notification', config) as Promise<void>
}

export type { LLMConfig, TestConnectionResult, NotificationConfig }