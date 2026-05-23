<template>
  <div class="chat-layout">
    <!-- 侧边栏 -->
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="sidebar-header">
        <div class="brand">
          <div class="logo">
            <svg viewBox="0 0 24 24" width="32" height="32" fill="none">
              <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
              <path d="M8 12h8M12 8v8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </div>
          <span v-if="!sidebarCollapsed" class="brand-name">企业分析</span>
        </div>
        <button class="collapse-btn" @click="sidebarCollapsed = !sidebarCollapsed">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor">
            <path v-if="sidebarCollapsed" d="M9 18l6-6-6-6"/>
            <path v-else d="M15 18l-6-6 6-6"/>
          </svg>
        </button>
      </div>

      <div class="sidebar-content">
        <!-- 新建对话按钮 -->
        <button class="new-chat-btn" @click="startNewChat">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor">
            <line x1="12" y1="5" x2="12" y2="19"/>
            <line x1="5" y1="12" x2="19" y2="12"/>
          </svg>
          <span v-if="!sidebarCollapsed">新建对话</span>
        </button>

        <!-- 通讯录按钮 -->
        <button class="contact-btn" @click="showContacts = true">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor">
            <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
            <polyline points="22,6 12,13 2,6"/>
          </svg>
          <span v-if="!sidebarCollapsed">通讯录</span>
        </button>

        <div class="chat-list" v-if="!sidebarCollapsed">
          <div class="chat-list-title">历史对话</div>
          <div class="chat-item" 
               v-for="chat in chatStore.chatList" 
               :key="chat.id"
               :class="{ active: chatStore.currentChatId === chat.id }"
               @click="chatStore.switchChat(chat)">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor">
              <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
            </svg>
            <span class="chat-title" @dblclick.stop="startEditTitle(chat)">{{ chat.title || '新对话' }}</span>
            <button class="delete-chat-btn" @click.stop="confirmDeleteChat(chat)" title="删除">
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor">
                <line x1="18" y1="6" x2="6" y2="18"/>
                <line x1="6" y1="6" x2="18" y2="18"/>
              </svg>
            </button>
          </div>
          <!-- 编辑标题输入框 -->
          <input 
            v-if="editingChatId"
            v-model="editingTitle"
            class="edit-title-input"
            @keydown.enter="saveTitle"
            @keydown.escape="cancelEdit"
            @blur="saveTitle"
            ref="titleInput"
            placeholder="输入标题..."
          />
        </div>
      </div>

      <div class="sidebar-footer">
        <div class="user-info" v-if="!sidebarCollapsed">
          <div class="avatar">{{ userStore.user?.username?.[0] || '游'[0] }}</div>
          <div class="user-details">
            <span class="username">{{ userStore.user?.username || '游客' }}</span>
            <span class="user-type" v-if="userStore.isGuestUser">游客 (剩余 {{ guestDaysLeft }} 天)</span>
            <span class="user-type" v-else>正式用户</span>
          </div>
        </div>
        <button class="logout-btn" @click="handleLogout" :title="sidebarCollapsed ? '退出登录' : ''">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor">
            <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4"/>
            <polyline points="16,17 21,12 16,7"/>
            <line x1="21" y1="12" x2="9" y2="12"/>
          </svg>
          <span v-if="!sidebarCollapsed">退出</span>
        </button>
      </div>
    </aside>

    <!-- 通讯录弹窗 -->
    <div class="modal-overlay" v-if="showContacts" @click.self="showContacts = false">
      <div class="contacts-modal">
        <div class="modal-header">
          <h3>通讯录</h3>
          <button class="close-btn" @click="showContacts = false">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor">
              <line x1="18" y1="6" x2="6" y2="18"/>
              <line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>
        <div class="modal-content">
          <div class="contact-item" v-for="contact in contacts" :key="contact.id" @click="useContact(contact)">
            <div class="contact-avatar">{{ contact.name?.[0] || contact.email[0] }}</div>
            <div class="contact-info">
              <div class="contact-name">{{ contact.name || '未命名' }}</div>
              <div class="contact-email">{{ contact.email }}</div>
              <div class="contact-remark" v-if="contact.remark">{{ contact.remark }}</div>
            </div>
          </div>
          <div class="empty-contacts" v-if="contacts.length === 0">
            暂无联系人
          </div>
        </div>
      </div>
    </div>

    <!-- 删除确认弹窗 -->
    <div class="modal-overlay" v-if="showDeleteConfirm" @click.self="showDeleteConfirm = false">
      <div class="delete-confirm-modal">
        <h3>删除对话</h3>
        <p>确定要删除「{{ deleteTargetChat?.title || '此对话' }}」吗？删除后将无法恢复。</p>
        <div class="delete-confirm-actions">
          <button class="cancel-btn" @click="showDeleteConfirm = false">取消</button>
          <button class="confirm-delete-btn" @click="doDeleteChat">删除</button>
        </div>
      </div>
    </div>

    <!-- 主聊天区域 -->
    <main class="chat-main">
      <!-- 欢迎页面 -->
      <div class="welcome-screen" v-if="chatStore.messages.length === 0">
        <div class="welcome-content">
          <div class="welcome-logo">
            <svg viewBox="0 0 24 24" width="64" height="64" fill="none">
              <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="1.5"/>
              <path d="M8 12h8M12 8v8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
            </svg>
          </div>
          <h1>你好，我是企业分析助手</h1>
          <p>我可以帮你分析企业数据、查询数据库、生成报告</p>
          
          <div class="suggestions">
            <div class="suggestion" @click="sendSuggestion('查询各部门员工数量')">
              <span>各部门员工数量</span>
            </div>
            <div class="suggestion" @click="sendSuggestion('查找薪资最高的10名员工')">
              <span>薪资最高的员工</span>
            </div>
            <div class="suggestion" @click="sendSuggestion('统计各部门平均薪资')">
              <span>各部门平均薪资</span>
            </div>
            <div class="suggestion" @click="sendSuggestion('显示所有部门的名称和所在城市')">
              <span>部门列表</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 聊天消息 -->
      <div class="chat-messages" ref="messagesContainer" v-else>
        <div class="messages-wrapper">
          <div 
            v-for="(msg, index) in chatStore.messages" 
            :key="msg.id || `msg-${index}-${typeof msg.timestamp === 'string' ? msg.timestamp : msg.timestamp?.getTime()}`"
            class="message"
            :class="msg.role">
            <div class="message-avatar">
              <div class="avatar" v-if="msg.role === 'user'">{{ (userStore.user?.username || '游')[0] }}</div>
              <div class="avatar assistant" v-else>
                <svg viewBox="0 0 24 24" width="20" height="20" fill="none">
                  <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
                  <path d="M8 12h8M12 8v8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </div>
            </div>
            <div class="message-content">
              <div class="message-text" v-html="formatMessage(msg.content)"></div>
            </div>
          </div>
          
          <div class="message assistant" v-if="chatStore.isLoading">
            <div class="message-avatar">
              <div class="avatar assistant">
                <svg viewBox="0 0 24 24" width="20" height="20" fill="none">
                  <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
                  <path d="M8 12h8M12 8v8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </div>
            </div>
            <div class="message-content">
              <div class="message-text typing">
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="chat-input-area">
        <div class="input-container">
          <textarea
            v-model="inputMessage"
            class="chat-input"
            placeholder="输入你的问题..."
            rows="1"
            @keydown.enter.exact.prevent="handleSend"
            @input="autoResize"
            ref="inputRef"
          ></textarea>
          <button class="send-btn" @click="handleSend" :disabled="!inputMessage.trim() || chatStore.isLoading">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor">
              <line x1="22" y1="2" x2="11" y2="13"/>
              <polygon points="22,2 15,22 11,13 2,9"/>
            </svg>
          </button>
        </div>
        <p class="input-hint">按 Enter 发送，Shift + Enter 换行</p>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useChatStore, type ChatItem } from '@/stores/chat'
import request from '@/api/request'

const router = useRouter()
const userStore = useAuthStore()
const chatStore = useChatStore()

const inputMessage = ref('')
const inputRef = ref<HTMLTextAreaElement | null>(null)
const messagesContainer = ref<HTMLElement | null>(null)
const sidebarCollapsed = ref(false)
const showContacts = ref(false)
const contacts = ref<{ id: number; email: string; name: string; remark: string }[]>([])

// 编辑标题相关
const editingChatId = ref<number | null>(null)
const editingTitle = ref('')
const titleInput = ref<HTMLInputElement | null>(null)

// 删除确认
const showDeleteConfirm = ref(false)
const deleteTargetChat = ref<ChatItem | null>(null)

const guestDaysLeft = computed(() => {
  if (!userStore.checkGuestExpiry) return 0
  const expire = localStorage.getItem('guest_expire')
  if (!expire) return 0
  const remaining = parseInt(expire) - Date.now()
  return Math.max(0, Math.ceil(remaining / (1000 * 60 * 60 * 24)))
})

const formatMessage = (content: string) => {
  // 处理内嵌图片 [IMAGE:name|type|base64data]
  content = content.replace(/\[IMAGE:([^\|]+)\|([^\|]+)\|([^\]]+)\]/g, (match, name, type, data) => {
    return `<img src="data:${type};base64,${data}" alt="${name}" style="max-width: 100%; border-radius: 8px; margin: 12px 0;" />`
  })

  // 处理图片引用，转换为实际图片标签
  // 匹配 !(...) 格式的图片路径
  content = content.replace(/!\(\/tmp\/([^)]+)\)/g, (match, filename) => {
    return `<img src="/api/agent/image/${filename}" alt="${filename}" style="max-width: 100%; border-radius: 8px; margin: 12px 0;" />`
  })

  // 处理 Markdown 图片语法
  content = content.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (match, alt, src) => {
    // 如果是 /tmp/ 路径，代理到后端
    if (src.startsWith('/tmp/')) {
      return `<img src="/api/agent/image/${encodeURIComponent(src)}" alt="${alt}" style="max-width: 100%; border-radius: 8px; margin: 12px 0;" />`
    }
    return `<img src="${src}" alt="${alt}" style="max-width: 100%; border-radius: 8px; margin: 12px 0;" />`
  })

  return content
    .replace(/```(\w*)\n?([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br>')
}

const autoResize = () => {
  if (inputRef.value) {
    inputRef.value.style.height = 'auto'
    inputRef.value.style.height = Math.min(inputRef.value.scrollHeight, 150) + 'px'
  }
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const handleSend = async () => {
  if (!inputMessage.value.trim() || chatStore.isLoading) return
  
  const message = inputMessage.value.trim()
  inputMessage.value = ''
  if (inputRef.value) inputRef.value.style.height = 'auto'
  
  await chatStore.sendMessage(message)
  scrollToBottom()
}

const sendSuggestion = (text: string) => {
  inputMessage.value = text
  handleSend()
}

const startNewChat = () => {
  chatStore.startNewChat()
  inputMessage.value = ''
}

const handleLogout = () => {
  userStore.logout()
  router.push('/login')
}

// 编辑标题
const startEditTitle = async (chat: ChatItem) => {
  editingChatId.value = chat.id
  editingTitle.value = chat.title || ''
  await nextTick()
  titleInput.value?.focus()
}

const saveTitle = async () => {
  if (editingChatId.value && editingTitle.value.trim()) {
    await chatStore.updateChatTitle(editingChatId.value, editingTitle.value.trim())
  }
  editingChatId.value = null
  editingTitle.value = ''
}

const cancelEdit = () => {
  editingChatId.value = null
  editingTitle.value = ''
}

// 删除确认
const confirmDeleteChat = (chat: ChatItem) => {
  deleteTargetChat.value = chat
  showDeleteConfirm.value = true
}

const doDeleteChat = async () => {
  if (deleteTargetChat.value) {
    await chatStore.deleteChat(deleteTargetChat.value.id)
  }
  showDeleteConfirm.value = false
  deleteTargetChat.value = null
}

// 加载通讯录
const loadContacts = async () => {
  try {
    const res = await request.get('/contacts')
    contacts.value = res.data || []
  } catch (e) {
    console.error('加载通讯录失败', e)
  }
}

const useContact = (contact: { email: string; name: string; remark?: string }) => {
  if (contact.remark) {
    inputMessage.value = `发送邮件给${contact.name}，邮箱：${contact.email}，备注：${contact.remark}`
  } else {
    inputMessage.value = `发送邮件给${contact.name}，邮箱：${contact.email}`
  }
  showContacts.value = false
}

onMounted(async () => {
  await chatStore.loadChatList()
  loadContacts()
})
</script>

<style scoped>
.chat-layout {
  display: flex;
  height: 100vh;
  background: #fafafa;
}

/* 侧边栏 */
.sidebar {
  width: 280px;
  background: white;
  border-right: 1px solid #e5e7eb;
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
}

.sidebar.collapsed {
  width: 64px;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid #e5e7eb;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo {
  width: 32px;
  height: 32px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  flex-shrink: 0;
}

.brand-name {
  font-weight: 700;
  font-size: 18px;
  color: #1f2937;
}

.collapse-btn {
  background: none;
  border: none;
  cursor: pointer;
  color: #6b7280;
  padding: 4px;
  border-radius: 4px;
}

.collapse-btn:hover {
  background: #f3f4f6;
}

.sidebar-content {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
}

.new-chat-btn {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 12px 16px;
  background: #4f46e5;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 24px;
  transition: background 0.2s;
}

.new-chat-btn:hover {
  background: #4338ca;
}

.contact-btn {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 12px 16px;
  background: white;
  color: #4b5563;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 16px;
  transition: all 0.2s;
}

.contact-btn:hover {
  background: #f3f4f6;
  border-color: #d1d5db;
}

.chat-list-title {
  font-size: 12px;
  color: #9ca3af;
  margin-bottom: 8px;
  padding-left: 8px;
}

.chat-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  color: #4b5563;
  font-size: 14px;
  margin-bottom: 4px;
  transition: background 0.2s;
}

.chat-item:hover {
  background: #f3f4f6;
}

.chat-item.active {
  background: #eef2ff;
  color: #4f46e5;
}

.chat-item span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid #e5e7eb;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.avatar {
  width: 36px;
  height: 36px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-weight: 600;
  font-size: 14px;
}

.avatar.assistant {
  background: white;
  border: 2px solid #e5e7eb;
  color: #4f46e5;
}

.user-details {
  display: flex;
  flex-direction: column;
}

.username {
  font-weight: 500;
  color: #1f2937;
  font-size: 14px;
}

.user-type {
  font-size: 12px;
  color: #9ca3af;
}

.logout-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 10px 12px;
  background: none;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  color: #6b7280;
  font-size: 14px;
  transition: all 0.2s;
}

.logout-btn:hover {
  background: #fef2f2;
  border-color: #fecaca;
  color: #ef4444;
}

/* 主聊天区域 */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #fafafa;
}

/* 欢迎页面 */
.welcome-screen {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
}

.welcome-content {
  text-align: center;
  max-width: 600px;
}

.welcome-logo {
  width: 100px;
  height: 100px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 32px;
  color: white;
}

.welcome-content h1 {
  font-size: 32px;
  font-weight: 700;
  color: #1f2937;
  margin-bottom: 12px;
}

.welcome-content p {
  color: #6b7280;
  font-size: 16px;
  margin-bottom: 40px;
}

.suggestions {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.suggestion {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 16px;
  cursor: pointer;
  transition: all 0.2s;
}

.suggestion:hover {
  border-color: #4f46e5;
  box-shadow: 0 4px 6px -1px rgba(79, 70, 229, 0.1);
}

.suggestion span {
  color: #4b5563;
  font-size: 14px;
}

/* 聊天消息 */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.messages-wrapper {
  max-width: 800px;
  margin: 0 auto;
}

.message {
  display: flex;
  gap: 16px;
  margin-bottom: 24px;
  animation: fadeIn 0.3s ease-out;
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
}

.message-content {
  max-width: 80%;
}

.message-text {
  background: white;
  padding: 16px 20px;
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  font-size: 15px;
  line-height: 1.6;
  color: #374151;
}

.message.user .message-text {
  background: #4f46e5;
  color: white;
  border: none;
  border-bottom-right-radius: 4px;
}

.message.assistant .message-text {
  border-bottom-left-radius: 4px;
}

.message-text pre {
  background: #f3f4f6;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 8px 0;
}

.message-text code {
  background: #f3f4f6;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Fira Code', monospace;
  font-size: 13px;
}

.message.user .message-text code {
  background: rgba(255, 255, 255, 0.2);
}

.typing {
  display: flex;
  gap: 4px;
  padding: 16px 24px;
}

.typing-dot {
  width: 8px;
  height: 8px;
  background: #9ca3af;
  border-radius: 50%;
  animation: typing 1.4s infinite;
}

.typing-dot:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-8px); }
}

/* 输入区域 */
.chat-input-area {
  padding: 16px 20px 24px;
  background: #fafafa;
}

.input-container {
  max-width: 800px;
  margin: 0 auto;
  display: flex;
  align-items: flex-end;
  gap: 12px;
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 8px 8px 8px 20px;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.input-container:focus-within {
  border-color: #4f46e5;
  box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
}

.chat-input {
  flex: 1;
  border: none;
  outline: none;
  resize: none;
  font-size: 15px;
  line-height: 1.5;
  max-height: 150px;
  padding: 8px 0;
  background: transparent;
  color: #1f2937;
}

.chat-input::placeholder {
  color: #9ca3af;
}

.send-btn {
  width: 40px;
  height: 40px;
  background: #4f46e5;
  color: white;
  border: none;
  border-radius: 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  flex-shrink: 0;
}

.send-btn:hover:not(:disabled) {
  background: #4338ca;
}

.send-btn:disabled {
  background: #d1d5db;
  cursor: not-allowed;
}

.input-hint {
  max-width: 800px;
  margin: 8px auto 0;
  font-size: 12px;
  color: #9ca3af;
  text-align: center;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

/* 通讯录弹窗 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.contacts-modal {
  background: white;
  border-radius: 16px;
  width: 400px;
  max-height: 500px;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px;
  border-bottom: 1px solid #e5e7eb;
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
  color: #1f2937;
}

.close-btn {
  background: none;
  border: none;
  cursor: pointer;
  color: #6b7280;
  padding: 4px;
  border-radius: 4px;
}

.close-btn:hover {
  background: #f3f4f6;
  color: #374151;
}

.modal-content {
  padding: 16px;
  max-height: 400px;
  overflow-y: auto;
}

.contact-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
}

.contact-item:hover {
  background: #f3f4f6;
}

.contact-avatar {
  width: 40px;
  height: 40px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-weight: 600;
  flex-shrink: 0;
}

.contact-info {
  flex: 1;
  min-width: 0;
}

.contact-name {
  font-weight: 500;
  color: #1f2937;
  margin-bottom: 2px;
}

.contact-email {
  font-size: 13px;
  color: #6b7280;
}

.contact-remark {
  font-size: 12px;
  color: #9ca3af;
  margin-top: 4px;
  padding: 4px 8px;
  background: #f3f4f6;
  border-radius: 4px;
  display: inline-block;
}

.empty-contacts {
  text-align: center;
  padding: 40px;
  color: #9ca3af;
}

/* 对话列表样式 */
.chat-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  color: #4b5563;
  font-size: 14px;
  margin-bottom: 4px;
  transition: background 0.2s;
  position: relative;
}

.chat-item:hover {
  background: #f3f4f6;
}

.chat-item.active {
  background: #eef2ff;
  color: #4f46e5;
}

.chat-item:hover .delete-chat-btn {
  opacity: 1;
}

.delete-chat-btn {
  opacity: 0;
  background: none;
  border: none;
  cursor: pointer;
  color: #9ca3af;
  padding: 4px;
  border-radius: 4px;
  flex-shrink: 0;
  transition: all 0.2s;
}

.delete-chat-btn:hover {
  background: #fee2e2;
  color: #ef4444;
}

.edit-title-input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #4f46e5;
  border-radius: 6px;
  font-size: 14px;
  outline: none;
  margin-bottom: 4px;
}

/* 删除确认弹窗 */
.delete-confirm-modal {
  background: white;
  border-radius: 12px;
  width: 320px;
  padding: 24px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
}

.delete-confirm-modal h3 {
  margin: 0 0 12px;
  font-size: 18px;
  color: #1f2937;
}

.delete-confirm-modal p {
  margin: 0 0 20px;
  color: #6b7280;
}

.delete-confirm-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.delete-confirm-actions button {
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.cancel-btn {
  background: white;
  border: 1px solid #e5e7eb;
  color: #6b7280;
}

.cancel-btn:hover {
  background: #f3f4f6;
}

.confirm-delete-btn {
  background: #ef4444;
  border: none;
  color: white;
}

.confirm-delete-btn:hover {
  background: #dc2626;
}
</style>
