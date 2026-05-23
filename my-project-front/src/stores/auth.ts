import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { User } from '@/types'
import { loginByEmail, guestLogin, logout as logoutApi, getCurrentUser } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('access_token'))
  const user = ref<User | null>(JSON.parse(localStorage.getItem('user') || 'null'))
  const isGuest = ref<boolean>(localStorage.getItem('is_guest') === 'true')
  const guestExpireTime = ref<number | null>(localStorage.getItem('guest_expire') ? parseInt(localStorage.getItem('guest_expire')!) : null)

  const isLoggedIn = computed(() => !!token.value)
  const isGuestUser = computed(() => isGuest.value)
  
  // 游客有效期一个月（毫秒）
  const GUEST_VALID_DURATION = 30 * 24 * 60 * 60 * 1000

  // 检查游客是否过期
  const checkGuestExpiry = () => {
    if (isGuest.value && guestExpireTime.value) {
      if (Date.now() > guestExpireTime.value) {
        logout()
        return false
      }
    }
    return true
  }

  // 邮箱登录
  const login = async (email: string, password: string) => {
    const res = await loginByEmail(email, password)
    token.value = res.data.access_token
    localStorage.setItem('access_token', res.data.access_token)
    isGuest.value = false
    localStorage.removeItem('is_guest')
    localStorage.removeItem('guest_expire')
    
    // 获取用户信息
    try {
      const userRes = await getCurrentUser()
      user.value = userRes.data
      localStorage.setItem('user', JSON.stringify(user.value))
    } catch {
      // 如果获取用户信息失败，使用邮箱作为用户名
      user.value = { id: 0, username: email, is_admin: false }
      localStorage.setItem('user', JSON.stringify(user.value))
    }
    
    return res.data
  }

  // 游客登录（直接使用硬编码的游客账号）
  const loginAsGuest = async () => {
    try {
      // 使用硬编码的游客账号
      const res = await loginByEmail('2312269286@qq.com', 'aaa123456')
      token.value = res.data.access_token
      localStorage.setItem('access_token', res.data.access_token)
      isGuest.value = true
      guestExpireTime.value = Date.now() + GUEST_VALID_DURATION
      localStorage.setItem('is_guest', 'true')
      localStorage.setItem('guest_expire', guestExpireTime.value.toString())
      user.value = { id: 0, username: '游客', is_admin: false }
      localStorage.setItem('user', JSON.stringify(user.value))
      return res.data
    } catch (err: any) {
      throw err
    }
  }

  // 登出
  const logout = () => {
    try {
      logoutApi()
    } catch {}
    token.value = null
    user.value = null
    isGuest.value = false
    guestExpireTime.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('user')
    localStorage.removeItem('is_guest')
    localStorage.removeItem('guest_expire')
  }

  // 初始化时检查游客状态
  if (isGuest.value) {
    checkGuestExpiry()
  }

  return {
    token,
    user,
    isLoggedIn,
    isGuestUser,
    login,
    loginAsGuest,
    logout,
    checkGuestExpiry
  }
})
