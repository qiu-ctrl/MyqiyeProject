export interface User {
  id: number
  username: string
  email?: string
  is_admin: boolean
}

export interface LoginRequest {
  username: string
  password: string
}

export interface RegisterRequest {
  username: string
  email: string
  password: string
  confirmPassword?: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
}

export interface ChatMessage {
  id?: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp?: Date
}

export interface ChatRequest {
  question: string
  thread_id?: string
}

export interface ChatResponse {
  answer: string
  sql?: string
  thread_id?: string
}
