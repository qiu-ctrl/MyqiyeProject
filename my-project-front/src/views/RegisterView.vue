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
        <h1>创建账号</h1>
        <p class="subtitle">加入我们，开始智能分析之旅</p>
      </div>

      <form @submit.prevent="handleRegister" class="auth-form">
        <div class="form-group">
          <label class="form-label">邮箱</label>
          <input
            v-model="email"
            type="email"
            class="form-input"
            :class="{ error: errors.email }"
            placeholder="请输入邮箱"
            @input="errors.email = ''"
          />
          <span v-if="errors.email" class="form-error">{{ errors.email }}</span>
        </div>

        <div class="form-group">
          <label class="form-label">用户名</label>
          <input
            v-model="username"
            type="text"
            class="form-input"
            :class="{ error: errors.username }"
            placeholder="请输入用户名"
            @input="errors.username = ''"
          />
          <span v-if="errors.username" class="form-error">{{ errors.username }}</span>
        </div>

        <div class="form-group">
          <label class="form-label">密码</label>
          <input
            v-model="password"
            type="password"
            class="form-input"
            :class="{ error: errors.password }"
            placeholder="请输入密码（至少8位）"
            @input="errors.password = ''"
          />
          <div class="password-strength" v-if="password">
            <div class="strength-bar">
              <div class="strength-fill" :class="passwordStrength.class" :style="{ width: passwordStrength.width }"></div>
            </div>
            <span class="strength-text" :class="passwordStrength.class">{{ passwordStrength.text }}</span>
          </div>
          <span v-if="errors.password" class="form-error">{{ errors.password }}</span>
        </div>

        <div class="form-group">
          <label class="form-label">确认密码</label>
          <input
            v-model="confirmPassword"
            type="password"
            class="form-input"
            :class="{ error: errors.confirmPassword }"
            placeholder="请再次输入密码"
            @input="errors.confirmPassword = ''"
          />
          <span v-if="errors.confirmPassword" class="form-error">{{ errors.confirmPassword }}</span>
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

        <div class="form-group checkbox-group">
          <label class="checkbox-label">
            <input v-model="agreeTerms" type="checkbox" />
            <span>我已阅读并同意 <a href="#" class="link">《服务条款》</a> 和 <a href="#" class="link">《隐私政策》</a></span>
          </label>
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading || !agreeTerms">
          <span v-if="loading" class="spinner">⟳</span>
          <span v-else>注 册</span>
        </button>

        <span v-if="errors.general" class="form-error error-message">{{ errors.general }}</span>
      </form>

      <p class="auth-footer">
        已有账号？ <router-link to="/login" class="link">立即登录</router-link>
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/api/request'

const router = useRouter()
const authStore = useAuthStore()

const email = ref('')
const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const code = ref('')
const agreeTerms = ref(false)
const loading = ref(false)
const sendingCode = ref(false)
const countdown = ref(0)

const errors = ref<{
  email: string
  username: string
  password: string
  confirmPassword: string
  code: string
  general: string
}>({
  email: '',
  username: '',
  password: '',
  confirmPassword: '',
  code: '',
  general: ''
})

const passwordStrength = computed(() => {
  const pwd = password.value
  if (!pwd) return { class: '', text: '', width: '0%' }
  
  let strength = 0
  if (pwd.length >= 8) strength++
  if (/[a-z]/.test(pwd)) strength++
  if (/[A-Z]/.test(pwd)) strength++
  if (/[0-9]/.test(pwd)) strength++
  if (/[^a-zA-Z0-9]/.test(pwd)) strength++

  if (strength <= 2) return { class: 'weak', text: '弱', width: '33%' }
  if (strength <= 3) return { class: 'medium', text: '中等', width: '66%' }
  return { class: 'strong', text: '强', width: '100%' }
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
    await api.post('/auth/send-code', { email: email.value, type: 'register' })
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
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value)) {
    errors.value.email = '请输入有效的邮箱地址'
    valid = false
  }
  
  if (!username.value) {
    errors.value.username = '请输入用户名'
    valid = false
  } else if (username.value.length < 2) {
    errors.value.username = '用户名至少2个字符'
    valid = false
  }
  
  if (!password.value) {
    errors.value.password = '请输入密码'
    valid = false
  } else if (password.value.length < 8) {
    errors.value.password = '密码至少8位'
    valid = false
  }
  
  if (!confirmPassword.value) {
    errors.value.confirmPassword = '请确认密码'
    valid = false
  } else if (password.value !== confirmPassword.value) {
    errors.value.confirmPassword = '两次密码不一致'
    valid = false
  }
  
  if (!code.value) {
    errors.value.code = '请输入验证码'
    valid = false
  }
  
  return valid
}

const handleRegister = async () => {
  if (!validate()) return

  loading.value = true
  errors.value.general = ''

  try {
    await api.post('/auth/register', {
      email: email.value,
      username: username.value,
      password: password.value,
      code: code.value
    })
    
    // 注册成功后自动登录
    await authStore.login(email.value, password.value)
    router.push('/chat')
  } catch (err: any) {
    errors.value.general = err.response?.data?.detail || '注册失败，请重试'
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

.password-strength {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}

.strength-bar {
  flex: 1;
  height: 4px;
  background: var(--gray-200);
  border-radius: 2px;
  overflow: hidden;
}

.strength-fill {
  height: 100%;
  transition: all 0.3s;
}

.strength-fill.weak { background: var(--danger); }
.strength-fill.medium { background: var(--warning); }
.strength-fill.strong { background: var(--success); }

.strength-text {
  font-size: 12px;
  font-weight: 500;
}

.strength-text.weak { color: var(--danger); }
.strength-text.medium { color: var(--warning); }
.strength-text.strong { color: var(--success); }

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

.checkbox-group {
  margin-bottom: 24px;
}

.checkbox-label {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  cursor: pointer;
  font-size: 14px;
  color: var(--gray-600);
}

.checkbox-label input {
  margin-top: 3px;
  width: 16px;
  height: 16px;
}

.error-message {
  display: block;
  text-align: center;
  margin-top: 16px;
}

.auth-footer {
  text-align: center;
  margin-top: 24px;
  color: var(--gray-600);
  font-size: 14px;
}
</style>
