<template>
  <div class="auth-page">
    <div class="auth-container">
      <div class="auth-header">
        <div class="logo">
          <svg viewBox="0 0 24 24" width="48" height="48" fill="none">
            <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
            <path d="M8 12h8M12 8v8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
        </div>
        <h1>找回密码</h1>
        <p class="subtitle">输入注册邮箱，我们会发送重置链接</p>
      </div>

      <form @submit.prevent="handleReset" class="auth-form">
        <div class="form-group">
          <label class="form-label">邮箱</label>
          <input
            v-model="email"
            type="email"
            class="form-input"
            :class="{ error: errors.email }"
            placeholder="请输入注册邮箱"
            @input="errors.email = ''"
          />
          <span v-if="errors.email" class="form-error">{{ errors.email }}</span>
        </div>

        <div class="form-group">
          <label class="form-label">验证码</label>
          <div class="code-input">
            <input
              v-model="code"
              type="text"
              class="form-input"
              :class="{ error: errors.code }"
              placeholder="请输入邮箱验证码"
              @input="errors.code = ''"
            />
            <button 
              type="button" 
              class="btn btn-code" 
              :disabled="countdown > 0 || sendingCode"
              @click="sendCode"
            >
              {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
            </button>
          </div>
          <span v-if="errors.code" class="form-error">{{ errors.code }}</span>
        </div>

        <div class="form-group">
          <label class="form-label">新密码</label>
          <input
            v-model="newPassword"
            type="password"
            class="form-input"
            :class="{ error: errors.password }"
            placeholder="请输入新密码（至少8位）"
            @input="errors.password = ''"
          />
          <span v-if="errors.password" class="form-error">{{ errors.password }}</span>
        </div>

        <div class="form-group">
          <label class="form-label">确认新密码</label>
          <input
            v-model="confirmPassword"
            type="password"
            class="form-input"
            :class="{ error: errors.confirmPassword }"
            placeholder="请再次输入新密码"
            @input="errors.confirmPassword = ''"
          />
          <span v-if="errors.confirmPassword" class="form-error">{{ errors.confirmPassword }}</span>
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
          <span v-if="loading" class="spinner">⟳</span>
          <span v-else>重置密码</span>
        </button>

        <span v-if="errors.general" class="form-error error-message">{{ errors.general }}</span>
        <span v-if="success" class="success-message">密码重置成功！</span>
      </form>

      <p class="auth-footer">
        <router-link to="/login" class="link">返回登录</router-link>
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/request'

const router = useRouter()

const email = ref('')
const code = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const sendingCode = ref(false)
const countdown = ref(0)
const success = ref(false)

const errors = ref<{
  email: string
  code: string
  password: string
  confirmPassword: string
  general: string
}>({
  email: '',
  code: '',
  password: '',
  confirmPassword: '',
  general: ''
})

const sendCode = async () => {
  if (!email.value) {
    errors.value.email = '请输入邮箱'
    return
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value)) {
    errors.value.email = '请输入有效的邮箱地址'
    return
  }

  sendingCode.value = true
  try {
    await api.post('/auth/send-code', { email: email.value, type: 'reset' })
    countdown.value = 60
    const timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) clearInterval(timer)
    }, 1000)
  } catch (err: any) {
    errors.value.general = err.response?.data?.detail || '发送验证码失败'
  } finally {
    sendingCode.value = false
  }
}

const validate = () => {
  let valid = true
  
  if (!email.value) {
    errors.value.email = '请输入邮箱'
    valid = false
  }
  
  if (!code.value) {
    errors.value.code = '请输入验证码'
    valid = false
  }
  
  if (!newPassword.value) {
    errors.value.password = '请输入新密码'
    valid = false
  } else if (newPassword.value.length < 8) {
    errors.value.password = '密码至少8位'
    valid = false
  }
  
  if (!confirmPassword.value) {
    errors.value.confirmPassword = '请确认新密码'
    valid = false
  } else if (newPassword.value !== confirmPassword.value) {
    errors.value.confirmPassword = '两次密码不一致'
    valid = false
  }
  
  return valid
}

const handleReset = async () => {
  if (!validate()) return

  loading.value = true
  errors.value.general = ''

  try {
    await api.post('/auth/reset-password', {
      email: email.value,
      code: code.value,
      newPassword: newPassword.value
    })
    
    success.value = true
    setTimeout(() => {
      router.push('/login')
    }, 2000)
  } catch (err: any) {
    errors.value.general = err.response?.data?.detail || '重置失败，请重试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.auth-container {
  width: 100%;
  max-width: 420px;
  background: white;
  border-radius: 24px;
  padding: 48px 40px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
  animation: fadeIn 0.5s ease-out;
}

.auth-header {
  text-align: center;
  margin-bottom: 40px;
}

.logo {
  width: 80px;
  height: 80px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
  color: white;
}

.auth-header h1 {
  font-size: 28px;
  font-weight: 700;
  color: var(--gray-800);
  margin-bottom: 8px;
}

.subtitle {
  color: var(--gray-500);
  font-size: 14px;
}

.auth-form {
  margin-bottom: 24px;
}

.code-input {
  display: flex;
  gap: 12px;
}

.code-input .form-input {
  flex: 1;
}

.btn-code {
  padding: 12px 16px;
  white-space: nowrap;
  background: var(--gray-100);
  color: var(--gray-700);
  border: 1px solid var(--gray-300);
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-code:hover:not(:disabled) {
  background: var(--gray-200);
}

.btn-code:disabled {
  cursor: not-allowed;
  opacity: 0.7;
}

.error-message {
  display: block;
  text-align: center;
  margin-top: 16px;
}

.success-message {
  display: block;
  text-align: center;
  margin-top: 16px;
  color: var(--success);
  font-weight: 500;
}

.auth-footer {
  text-align: center;
  margin-top: 24px;
}
</style>
