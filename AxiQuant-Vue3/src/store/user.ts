import { defineStore } from 'pinia'
import { ref, reactive } from 'vue'

interface UserInfo {
  id: number
  username: string
  email: string
  role: string
  avatar: string
}

export const useUserStore = defineStore('user', () => {
  const token = ref<string>(localStorage.getItem('token') || '')
  const userInfo = reactive<UserInfo>({
    id: 0,
    username: '',
    email: '',
    role: '',
    avatar: '',
  })
  const permissions = ref<string[]>([])

  function setToken(newToken: string): void {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  function clearToken(): void {
    token.value = ''
    userInfo.id = 0
    userInfo.username = ''
    userInfo.email = ''
    userInfo.role = ''
    userInfo.avatar = ''
    permissions.value = []
    localStorage.removeItem('token')
  }

  return {
    token,
    userInfo,
    permissions,
    setToken,
    clearToken,
  }
})