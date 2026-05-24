import request from './request'

export interface BillingPlan {
  name: string
  plan_key: string
  price_usd: number
  credits_grant: number
  description: string
  features: string[]
}

export interface BillingInfo {
  credits_balance: number
  is_vip: boolean
  vip_plan: string | null
  vip_expires_at: string | null
  vip_is_lifetime: boolean
}

export interface BillingPlansResponse {
  code: number
  msg: string
  data: {
    plans: BillingPlan[]
    billing: BillingInfo
  }
}

export function getBillingPlans(): Promise<BillingPlansResponse> {
  return request.get('/billing/plans') as Promise<BillingPlansResponse>
}