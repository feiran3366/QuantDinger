import request from './request'

export interface SimStrategy {
  id: string
  name: string
  code: string
  status: string
  created_at: string
  updated_at: string
}

export interface SimTrade {
  id: string
  strategy_id: string
  symbol: string
  side: string
  price: number
  quantity: number
  commission: number
  pnl: number
  timestamp: string
}

export interface Snapshot {
  id: string
  strategy_id: string
  equity: number
  cash: number
  positions: string
  timestamp: string
}

export interface SimStats {
  total_trades: number
  win_rate: number
  total_pnl: number
  cumulative_return_pct: number
  max_drawdown_pct: number
  max_drawdown: number
  sharpe_ratio: number
}

export interface CreateSimStrategyParams {
  name: string
  code: string
  symbol?: string
  timeframe?: string
  initial_capital?: number
}

export function listSimStrategies(): Promise<SimStrategy[]> {
  return request.get('/sim-strategies') as Promise<SimStrategy[]>
}

export function createSimStrategy(params: CreateSimStrategyParams): Promise<SimStrategy> {
  return request.post('/sim-strategies', params) as Promise<SimStrategy>
}

export function getSimStrategy(id: string): Promise<SimStrategy> {
  return request.get(`/sim-strategies/${id}`) as Promise<SimStrategy>
}

export function deleteSimStrategy(id: string): Promise<void> {
  return request.delete(`/sim-strategies/${id}`) as Promise<void>
}

export function startSimStrategy(id: string): Promise<void> {
  return request.post(`/sim-strategies/${id}/start`) as Promise<void>
}

export function stopSimStrategy(id: string): Promise<void> {
  return request.post(`/sim-strategies/${id}/stop`) as Promise<void>
}

export function listSimTrades(strategyId: string): Promise<SimTrade[]> {
  return request.get(`/sim-strategies/${strategyId}/trades`) as Promise<SimTrade[]>
}

export function listSnapshots(strategyId: string): Promise<Snapshot[]> {
  return request.get(`/sim-strategies/${strategyId}/snapshots`) as Promise<Snapshot[]>
}

export function getSimStats(strategyId: string): Promise<SimStats> {
  return request.get(`/sim-strategies/${strategyId}/stats`) as Promise<SimStats>
}