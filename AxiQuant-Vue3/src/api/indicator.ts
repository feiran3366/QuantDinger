import request from './request'

export interface Indicator {
  id: number
  name: string
  code: string
  description: string
  is_buy: number
  pricing_type: string
  price: number
  vip_free: number
  publish_to_community: number
  createtime: string
  updatetime: string
}

export interface VerifyResult {
  status: string
  output?: unknown[]
  error?: string
  metrics?: Record<string, unknown>
}

export interface AiGenerateResult {
  code: string
  name: string
  description: string
  verified: boolean
  error?: string
}

export interface IndicatorParam {
  name: string
  type: string
  default_value: string
  description: string
}

export interface CallResult {
  values: unknown[]
}

export interface ApiResponse<T> {
  code: number
  msg: string
  data: T
}

export function getIndicators(): Promise<ApiResponse<Indicator[]>> {
  return request.get('/indicator/getIndicators') as Promise<ApiResponse<Indicator[]>>
}

export function saveIndicator(data: Partial<Indicator>): Promise<ApiResponse<Indicator>> {
  return request.post('/indicator/saveIndicator', data) as Promise<ApiResponse<Indicator>>
}

export function deleteIndicator(id: number): Promise<ApiResponse<void>> {
  return request.post('/indicator/deleteIndicator', { id }) as Promise<ApiResponse<void>>
}

export function verifyCode(code: string, name?: string): Promise<ApiResponse<VerifyResult>> {
  return request.post('/indicator/verifyCode', { code, name }) as Promise<ApiResponse<VerifyResult>>
}

export function aiGenerate(prompt: string, model?: string): Promise<ApiResponse<AiGenerateResult>> {
  return request.post('/indicator/aiGenerate', { prompt, model }) as Promise<ApiResponse<AiGenerateResult>>
}

export function getIndicatorParams(indicatorId: number): Promise<ApiResponse<IndicatorParam[]>> {
  return request.get('/indicator/getIndicatorParams', { params: { indicator_id: indicatorId } }) as Promise<ApiResponse<IndicatorParam[]>>
}

export function callIndicator(indicatorId: number, params?: Record<string, unknown>): Promise<ApiResponse<CallResult>> {
  return request.post('/indicator/callIndicator', { indicator_id: indicatorId, params }) as Promise<ApiResponse<CallResult>>
}