import request from './request'

export interface MarketIndicator {
  id: number
  name: string
  description: string
  pricing_type: string
  price: number
  vip_free: number
  purchase_count: number
  avg_rating: number
  rating_count: number
  view_count: number
  name_i18n?: Record<string, string>
  description_i18n?: Record<string, string>
}

export interface MarketIndicatorListResult {
  items: MarketIndicator[]
  total: number
  page: number
  page_size: number
}

export interface IndicatorDetail extends MarketIndicator {
  code: string
  user_id: number
}

export interface PurchaseItem {
  id: number
  indicator_id: number
  indicator_name: string
  indicator_code: string
  price: number
  purchased_at: string
}

export interface Comment {
  id: number
  user_id: number
  user_nickname: string
  rating: number
  content: string
  created_at: string
}

export interface MarketIndicatorParams {
  page?: number
  page_size?: number
  keyword?: string
  pricing_type?: string
  sort_by?: string
}

export function getMarketIndicators(params: MarketIndicatorParams): Promise<MarketIndicatorListResult> {
  return request.get('/community/indicators', { params }) as Promise<MarketIndicatorListResult>
}

export function getIndicatorDetail(id: number): Promise<IndicatorDetail> {
  return request.get(`/community/indicators/${id}`) as Promise<IndicatorDetail>
}

export function purchaseIndicator(id: number): Promise<{ indicator_id: number; buyer_id: number }> {
  return request.post(`/community/indicators/${id}/purchase`) as Promise<{ indicator_id: number; buyer_id: number }>
}

export function getMyPurchases(): Promise<PurchaseItem[]> {
  return request.get('/community/my-purchases') as Promise<PurchaseItem[]>
}

export function getComments(indicatorId: number): Promise<Comment[]> {
  return request.get(`/community/indicators/${indicatorId}/comments`) as Promise<Comment[]>
}

export function addComment(indicatorId: number, data: { rating: number; content: string }): Promise<void> {
  return request.post(`/community/indicators/${indicatorId}/comments`, data) as Promise<void>
}