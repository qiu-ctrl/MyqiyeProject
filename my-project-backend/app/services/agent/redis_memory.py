"""
Redis 短期记忆服务 - 用于 Agent 多轮对话记忆
"""
import json
import time
from typing import Optional, List
from app.core.config import settings
from app.core.redis import get_redis_client


class ConversationMemory:
    """
    基于 Redis 的对话短期记忆
    - 每个用户/会话维护独立的记忆
    - 自动过期清理
    """
    
    # 记忆存储时间（7天）
    MEMORY_EXPIRE_SECONDS = 7 * 24 * 3600
    # 最大记忆条数
    MAX_MEMORY_SIZE = 100
    
    def __init__(self):
        self._client = None
    
    @property
    def client(self):
        """获取 Redis 客户端（延迟初始化）"""
        if self._client is None:
            self._client = get_redis_client()
        return self._client
    
    def _get_key(self, thread_id: str) -> str:
        """生成记忆存储的 Redis key"""
        return f"agent:memory:{thread_id}"
    
    def add_message(self, thread_id: str, role: str, content: str) -> bool:
        """
        添加对话消息到记忆
        
        Args:
            thread_id: 会话/线程ID
            role: user / assistant / system
            content: 消息内容
        
        Returns:
            是否成功
        """
        if not self.client:
            return False
        
        try:
            key = self._get_key(thread_id)
            
            # 构建消息
            message = {
                "role": role,
                "content": content,
                "timestamp": time.time()
            }
            
            # 存储到列表
            self.client.rpush(key, json.dumps(message, ensure_ascii=False))
            
            # 设置过期时间
            self.client.expire(key, self.MEMORY_EXPIRE_SECONDS)
            
            # 限制记忆长度
            current_size = self.client.llen(key)
            if current_size > self.MAX_MEMORY_SIZE:
                self.client.ltrim(key, current_size - self.MAX_MEMORY_SIZE, -1)
            
            return True
        except Exception as e:
            print(f"添加记忆失败: {e}")
            return False
    
    def get_history(self, thread_id: str, limit: int = 50) -> List[dict]:
        """
        获取对话历史
        
        Args:
            thread_id: 会话/线程ID
            limit: 返回的最大条数
        
        Returns:
            消息列表
        """
        if not self.client:
            return []
        
        try:
            key = self._get_key(thread_id)
            messages = self.client.lrange(key, -limit, -1)
            return [json.loads(msg) for msg in messages]
        except Exception as e:
            print(f"获取历史失败: {e}")
            return []
    
    def get_history_for_context(self, thread_id: str, max_tokens: int = 2000) -> str:
        """
        获取用于上下文的格式化历史记录
        
        Args:
            thread_id: 会话/线程ID
            max_tokens: 最大 token 数（估算）
        
        Returns:
            格式化的历史字符串
        """
        history = self.get_history(thread_id)
        
        if not history:
            return ""
        
        # 格式化为对话字符串
        context_parts = []
        estimated_tokens = 0
        
        for msg in history:
            role_label = {
                "user": "用户",
                "assistant": "助手",
                "system": "系统"
            }.get(msg["role"], msg["role"])
            
            part = f"{role_label}: {msg['content']}"
            part_tokens = len(part) // 4  # 粗略估算
            
            if estimated_tokens + part_tokens > max_tokens:
                break
            
            context_parts.append(part)
            estimated_tokens += part_tokens
        
        return "\n".join(context_parts)
    
    def clear_history(self, thread_id: str) -> bool:
        """
        清除指定会话的记忆
        
        Args:
            thread_id: 会话/线程ID
        
        Returns:
            是否成功
        """
        if not self.client:
            return False
        
        try:
            key = self._get_key(thread_id)
            self.client.delete(key)
            return True
        except Exception as e:
            print(f"清除历史失败: {e}")
            return False
    
    def get_all_threads(self) -> List[str]:
        """
        获取所有会话ID（用于管理）
        
        Returns:
            线程ID列表
        """
        if not self.client:
            return []
        
        try:
            pattern = "agent:memory:*"
            keys = self.client.keys(pattern)
            return [key.replace("agent:memory:", "") for key in keys]
        except Exception as e:
            print(f"获取会话列表失败: {e}")
            return []


# 全局单例
_conversation_memory: Optional[ConversationMemory] = None


def get_conversation_memory() -> ConversationMemory:
    """获取对话记忆实例"""
    global _conversation_memory
    if _conversation_memory is None:
        _conversation_memory = ConversationMemory()
    return _conversation_memory
