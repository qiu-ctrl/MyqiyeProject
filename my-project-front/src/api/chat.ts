import api from './request'
import type { ChatRequest, ChatResponse } from '@/types'

// 发送聊天消息
export const sendChat = (data: ChatRequest) => {
  return api.post<ChatResponse>('/agent/chat', data)
}

// 获取聊天历史
export const getChatHistory = (threadId: string) => {
  return api.get(`/agent/history/${threadId}`)
}

// 清空聊天历史
export const clearChatHistory = (threadId: string) => {
  return api.delete(`/agent/history/${threadId}`)
}

// 获取 Agent 状态
export const getAgentStatus = () => {
  return api.get('/agent/status')
}
