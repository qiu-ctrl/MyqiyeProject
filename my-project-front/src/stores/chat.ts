import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { ChatMessage } from '@/types'
import { sendChat, getChatHistory, clearChatHistory } from '@/api/chat'
import request from '@/api/request'

export interface ChatItem {
  id: number
  user_id: number
  title: string | null
  thread_id: string
  create_time: string | null
  update_time: string | null
}

export const useChatStore = defineStore('chat', () => {
  const messages = ref<ChatMessage[]>([])
  const threadId = ref<string>('')
  const currentChatId = ref<number | null>(null)
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const chatList = ref<ChatItem[]>([])

  // 是否已加载过
  const hasLoadedHistory = ref<Set<string>>(new Set())

  // 加载对话列表
  const loadChatList = async () => {
    try {
      const res = await request.get('/chats')
      chatList.value = res.data || []
    } catch {}
  }

  // 创建新对话
  const createChat = async (title?: string) => {
    try {
      const res = await request.post('/chats', { title })
      const chat = res.data
      chatList.value.unshift(chat)
      return chat
    } catch (e) {
      console.error('创建对话失败', e)
      return null
    }
  }

  // 更新对话标题
  const updateChatTitle = async (chatId: number, title: string) => {
    try {
      await request.put(`/chats/${chatId}`, { title })
      const chat = chatList.value.find(c => c.id === chatId)
      if (chat) chat.title = title
    } catch (e) {
      console.error('更新标题失败', e)
    }
  }

  // 删除对话
  const deleteChat = async (chatId: number) => {
    try {
      await request.delete(`/chats/${chatId}`)
      chatList.value = chatList.value.filter(c => c.id !== chatId)
      if (currentChatId.value === chatId) {
        currentChatId.value = null
        threadId.value = ''
        messages.value = []
        hasLoadedHistory.value.clear()
      }
    } catch (e) {
      console.error('删除对话失败', e)
    }
  }

  // 切换对话
  const switchChat = async (chat: ChatItem) => {
    // 如果点击的是当前对话，不做任何操作
    if (currentChatId.value === chat.id) {
      return
    }
    
    // 保存当前对话的 thread_id
    const prevThreadId = threadId.value
    
    // 切换到新对话
    currentChatId.value = chat.id
    threadId.value = chat.thread_id
    messages.value = []
    
    // 加载历史记录
    await loadHistory(chat.thread_id)
  }

  // 加载历史记录
  const loadHistory = async (tid: string) => {
    if (!tid) return
    
    // 如果已经加载过，直接使用缓存
    if (hasLoadedHistory.value.has(tid)) {
      return
    }
    
    try {
      const res = await getChatHistory(tid)
      messages.value = res.data.map((msg: any) => ({
        role: msg.role,
        content: msg.content,
        timestamp: new Date(msg.timestamp)
      }))
      // 标记已加载
      hasLoadedHistory.value.add(tid)
    } catch {}
  }

  // 发送消息
  const sendMessage = async (content: string) => {
    if (!content.trim() || isLoading.value) return

    // 添加用户消息
    messages.value.push({
      id: Date.now().toString(),
      role: 'user',
      content: content.trim(),
      timestamp: new Date()
    })

    isLoading.value = true
    error.value = null

    try {
      const res = await sendChat({ 
        question: content,
        thread_id: threadId.value || undefined
      })

      // 如果是新对话（没有 thread_id），创建对话记录
      if (res.data.thread_id && !threadId.value) {
        threadId.value = res.data.thread_id
        const chat = await createChat()
        if (chat) {
          currentChatId.value = chat.id
          hasLoadedHistory.value.add(chat.thread_id)
          // 更新标题为第一句话
          const title = content.substring(0, 30) + (content.length > 30 ? '...' : '')
          await updateChatTitle(chat.id, title)
        }
      }

      // 添加助手回复
      messages.value.push({
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: res.data.answer,
        timestamp: new Date()
      })
    } catch (err: any) {
      error.value = err.response?.data?.detail || '发送失败，请重试'
      messages.value.push({
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `错误: ${error.value}`,
        timestamp: new Date()
      })
    } finally {
      isLoading.value = false
    }
  }

  // 清空聊天（不清除记忆）
  const clearMessages = async () => {
    messages.value = []
  }

  // 新建对话
  const startNewChat = async () => {
    currentChatId.value = null
    threadId.value = ''
    messages.value = []
  }

  return {
    messages,
    threadId,
    currentChatId,
    isLoading,
    error,
    chatList,
    loadChatList,
    createChat,
    updateChatTitle,
    deleteChat,
    switchChat,
    loadHistory,
    sendMessage,
    clearMessages,
    startNewChat
  }
})
