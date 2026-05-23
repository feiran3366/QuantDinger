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

export function getLLMConfig(): Promise<LLMConfig> {
  return request.get('/settings/llm') as Promise<LLMConfig>
}

export function saveLLMConfig(config: LLMConfig): Promise<void> {
  return request.post('/settings/llm', config) as Promise<void>
}

export function testLLMConnection(config: LLMConfig): Promise<TestConnectionResult> {
  return request.post('/settings/llm/test', config) as Promise<TestConnectionResult>
}

export function getNotificationConfig(): Promise<NotificationConfig> {
  return request.get('/settings/notification') as Promise<NotificationConfig>
}

export function saveNotificationConfig(config: NotificationConfig): Promise<void> {
  return request.post('/settings/notification', config) as Promise<void>
}

export type { LLMConfig, TestConnectionResult, NotificationConfig }