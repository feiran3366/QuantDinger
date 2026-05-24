import request from './request'

export interface UserProfile {
  id: number
  username: string
  nickname: string
  avatar: string
  role: string
  email: string
  timezone: string
  credits: number
  vip_expires_at: string | null
  vip_plan: string | null
  vip_is_lifetime: boolean
  billing: Record<string, unknown>
  notification_settings: Record<string, unknown>
  permissions: string[]
}

export interface CreditsLogItem {
  id: number
  action: string
  amount: number
  balance_after: number
  feature: string
  remark: string
  created_at: string
}

export interface CreditsLogResult {
  items: CreditsLogItem[]
  total: number
  page: number
  page_size: number
}

export function getProfile(): Promise<UserProfile> {
  return request.get('/users/profile') as Promise<UserProfile>
}

export function updateProfile(data: { nickname?: string; avatar?: string; timezone?: string }): Promise<void> {
  return request.put('/users/profile/update', data) as Promise<void>
}

export function changePassword(data: { old_password: string; new_password: string }): Promise<void> {
  return request.post('/users/change-password', data) as Promise<void>
}

export function getCreditsLog(page: number = 1, pageSize: number = 20): Promise<CreditsLogResult> {
  return request.get('/users/my-credits-log', { params: { page, page_size: pageSize } }) as Promise<CreditsLogResult>
}