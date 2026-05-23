import api from './request'
import type { AuthResponse, RegisterRequest } from '@/types'

// 邮箱登录
export const loginByEmail = (email: string, password: string) => {
  return api.post<AuthResponse>('/auth/login', { username: email, password })
}

// 邮箱注册
export const registerByEmail = (data: RegisterRequest) => {
  return api.post('/auth/register', data)
}

// 发送验证码
export const sendVerificationCode = (email: string, type: 'register' | 'reset') => {
  return api.post('/auth/send-code', { email, type })
}

// 重置密码
export const resetPassword = (email: string, code: string, newPassword: string) => {
  return api.post('/auth/reset-password', { email, code, newPassword })
}

// 游客登录
export const guestLogin = () => {
  return api.post<AuthResponse>('/auth/guest')
}

// 获取当前用户
export const getCurrentUser = () => {
  return api.get('/auth/me')
}

// 登出
export const logout = () => {
  return api.post('/auth/logout')
}
