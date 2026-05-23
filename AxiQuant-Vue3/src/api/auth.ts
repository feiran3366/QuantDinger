import request from './request'

interface LoginParams {
  username: string
  password: string
}

interface LoginResult {
  token: string
  user: {
    id: number
    username: string
    email: string
    role: string
  }
}

interface UserInfoResult {
  id: number
  username: string
  email: string
  role: string
  avatar: string
  permissions: string[]
}

export function login(params: LoginParams): Promise<LoginResult> {
  return request.post('/auth/login', params) as Promise<LoginResult>
}

export function getInfo(): Promise<UserInfoResult> {
  return request.get('/auth/info') as Promise<UserInfoResult>
}

export function logout(): Promise<void> {
  return request.post('/auth/logout') as Promise<void>
}