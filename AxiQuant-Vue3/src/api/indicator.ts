import request from './request'

export interface Indicator {
  id: number
  name: string
  code: string
  description: string
  is_buy: number
  pinned: number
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

export interface PlotData {
  name: string
  data: (number | null)[]
  color: string
  overlay: boolean
  type: string   // 'line' | 'bar' | 'circle' etc.
}

export interface SignalData {
  type: string       // 'buy' | 'sell'
  text: string
  color: string
  data: (number | null)[]
}

export interface CallResult {
  df: Record<string, unknown>[]
  columns: string[]
  plots?: PlotData[]
  signals?: SignalData[]
}

export function getIndicators(): Promise<Indicator[]> {
  return request.get('/indicator/getIndicators') as Promise<Indicator[]>
}

export function saveIndicator(data: Partial<Indicator>): Promise<Indicator> {
  return request.post('/indicator/saveIndicator', data) as Promise<Indicator>
}

export function deleteIndicator(id: number): Promise<void> {
  return request.post('/indicator/deleteIndicator', { id }) as Promise<void>
}

export function pinIndicator(id: number, pinned: number): Promise<Indicator> {
  return request.post('/indicator/saveIndicator', { id, pinned }) as Promise<Indicator>
}

export function verifyCode(code: string, name?: string): Promise<VerifyResult> {
  return request.post('/indicator/verifyCode', { code, name }) as Promise<VerifyResult>
}

export async function aiGenerate(prompt: string, existingCode?: string, model?: string): Promise<AiGenerateResult> {
  const token = localStorage.getItem('token')
  const res = await fetch('/api/indicator/aiGenerate', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ prompt, existingCode, model }),
  })

  if (res.status === 401) {
    localStorage.removeItem('token')
    window.location.hash = '#/user/login'
    throw new Error('Unauthorized')
  }

  const text = await res.text()
  const lines = text.split('\n')

  let code = ''
  let error = ''

  for (const line of lines) {
    if (!line.startsWith('data: ')) continue
    const payload = line.slice(6)
    if (payload === '[DONE]') break
    try {
      const parsed = JSON.parse(payload)
      if (parsed.error) {
        error = parsed.error
      } else if (parsed.content) {
        code += parsed.content
      }
    } catch {
      // skip unparseable lines
    }
  }

  if (error) {
    return { code: '', name: '', description: '', verified: false, error }
  }

  const nameMatch = code.match(/my_indicator_name\s*=\s*["']([^"']+)["']/)
  const name = nameMatch ? nameMatch[1] : 'AI Indicator'

  return { code, name, description: prompt, verified: false }
}

export function getIndicatorParams(indicatorId: number): Promise<IndicatorParam[]> {
  return request.get('/indicator/getIndicatorParams', { params: { indicator_id: indicatorId } }) as Promise<IndicatorParam[]>
}

export function callIndicator(
  indicatorRef: number | string,
  klineData: Record<string, unknown>[],
  params?: Record<string, unknown>,
  currentIndicatorId?: number,
): Promise<CallResult> {
  return request.post('/indicator/callIndicator', {
    indicatorRef,
    klineData,
    params,
    currentIndicatorId,
  }) as Promise<CallResult>
}

// --- Interfaces ---

export interface KlineBar {
  time: number
  timestamp?: number
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface BacktestParams {
  indicatorCode: string
  symbol: string
  market: string
  timeframe: string
  startDate: string
  endDate: string
  initialCapital: number
  leverage: number
  commission: number
  slippage: number
  tradeDirection: 'long' | 'short' | 'both'
  enableMtf?: boolean
  strategyConfig?: Record<string, unknown>
}

export interface BacktestTrade {
  id: number
  type: 'long' | 'short'
  entryTime: string
  exitTime: string
  entryPrice: number
  exitPrice: number
  profit: number
  balance: number
  exitTag?: string
}

// Raw trade event from backend
export interface BacktestTradeEvent {
  time: string
  bar_time?: string
  type: string
  price: number
  amount: number
  profit: number
  balance: number
}

export interface BacktestResult {
  totalReturn: number
  maxDrawdown: number
  winRate: number
  profitFactor: number
  tradeCount?: number
  totalTrades?: number
  sharpeRatio?: number
  trades: BacktestTrade[]
  equityCurve: Array<{ time: string; value: number }>
  runId?: string
}

export interface BacktestHistoryRun {
  id: string
  indicatorId: number
  symbol: string
  market: string
  timeframe: string
  startDate: string
  endDate: string
  totalReturn: number
  maxDrawdown: number
  tradeCount: number
  createdAt: string
}

export interface CodeQualityHint {
  code: string
  severity: 'error' | 'warning' | 'info'
  message: string
  params?: Record<string, unknown>
}

export interface ExperimentStrategyScore {
  overallScore: number
  grade?: string
  components?: Record<string, number>
  summary?: Record<string, number>
  weights?: Record<string, number>
}

export interface ExperimentStrategyResult {
  totalReturn?: number | null
  annualReturn?: number | null
  maxDrawdown?: number | null
  sharpeRatio?: number | null
  profitFactor?: number | null
  winRate?: number | null
  totalTrades?: number | null
}

export interface ExperimentCandidate {
  name: string
  rank?: number
  source?: string
  reasoning?: string
  score: number | ExperimentStrategyScore
  overrides: Record<string, unknown>
  result?: ExperimentStrategyResult
  oosResult?: ExperimentStrategyResult
}

export interface ExperimentRegime {
  version?: string
  symbol?: string
  market?: string
  timeframe?: string
  regime?: string
  label?: string
  confidence?: number
  strategyFamilies?: string[]
}

export interface ExperimentResult {
  regime?: ExperimentRegime | null
  generatorHints?: Record<string, unknown> | null
  indicatorParams?: Array<{ name: string; type: string; default: number | string; description: string }>
  rounds?: Array<Record<string, unknown>>
  rankedStrategies?: ExperimentCandidate[]
  bestStrategyOutput?: Record<string, unknown> | null
  oosValidation?: Record<string, unknown> | null
  scoringWeights?: Record<string, number> | null
  experiment?: Record<string, unknown>
}

// --- Functions ---

export function getKline(
  symbol: string,
  market: string,
  timeframe: string,
  beforeTime?: number,   // Unix seconds — fetch bars older than this timestamp
  limit?: number,        // max bars to fetch (default 300 on backend)
): Promise<KlineBar[]> {
  return request.get('/indicator/kline', {
    params: {
      symbol, market, timeframe,
      ...(beforeTime != null ? { before_time: beforeTime } : {}),
      ...(limit != null ? { limit } : {}),
    },
  }) as Promise<KlineBar[]>
}

export function runBacktest(params: BacktestParams): Promise<BacktestResult> {
  return request.post('/indicator/backtest', params, { timeout: 300000 }) as Promise<BacktestResult>
}

export function getBacktestHistory(indicatorId: number): Promise<BacktestHistoryRun[]> {
  return request.get('/indicator/backtest/history', { params: { indicator_id: indicatorId } }) as Promise<BacktestHistoryRun[]>
}

export function getBacktestDetail(runId: string): Promise<BacktestResult> {
  return request.get('/indicator/backtest/get', { params: { run_id: runId } }) as Promise<BacktestResult>
}

export function codeQualityHints(code: string): Promise<CodeQualityHint[]> {
  return request.post('/indicator/codeQualityHints', { code }) as Promise<CodeQualityHint[]>
}

export function parseStrategyConfig(code: string): Promise<Record<string, unknown>> {
  return request.post('/indicator/parseStrategyConfig', { code }) as Promise<Record<string, unknown>>
}

export async function streamAiOptimize(payload: Record<string, unknown>, signal?: AbortSignal): Promise<ReadableStreamDefaultReader<string>> {
  const token = localStorage.getItem('token')
  const res = await fetch('/api/experiment/ai-optimize', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
    signal,
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  const reader = res.body!.getReader()
  const decoder = new TextDecoder()
  return {
    read: async () => {
      const { done, value } = await reader.read()
      if (done) return { done: true, value: '' }
      return { done: false, value: decoder.decode(value) }
    },
    releaseLock: () => reader.releaseLock(),
    cancel: (reason?: unknown) => reader.cancel(reason),
    closed: reader.closed,
  } as unknown as ReadableStreamDefaultReader<string>
}

export function runStructuredTune(payload: Record<string, unknown>): Promise<ExperimentResult> {
  return request.post('/experiment/structured-tune', payload) as Promise<ExperimentResult>
}