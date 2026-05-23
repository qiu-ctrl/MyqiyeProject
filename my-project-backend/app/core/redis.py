# app/core/redis.py
import redis
from app.core.config import settings
import json
import logging
import time
from typing import Optional

logger = logging.getLogger(__name__)

# Redis客户端（使用函数级缓存，延迟初始化）
_redis_client = None
_last_connection_attempt = 0
_connection_retry_interval = 5  # 重试间隔（秒）


def get_redis_client():
    """获取Redis客户端单例，支持自动重连"""
    global _redis_client, _last_connection_attempt
    
    if _redis_client is not None:
        try:
            _redis_client.ping()
            return _redis_client
        except:
            _redis_client = None
    
    # 如果距离上次连接尝试不足重试间隔，跳过
    current_time = time.time()
    if current_time - _last_connection_attempt < _connection_retry_interval:
        return None
    
    _last_connection_attempt = current_time
    
    try:
        _redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB or 0,
            password=settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5
        )
        _redis_client.ping()
        logger.info(f"✅ Redis连接成功: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
        return _redis_client
    except Exception as e:
        logger.warning(f"⚠️ Redis连接失败: {e}")
        _redis_client = None
        return None


def force_reconnect_redis():
    """强制重新连接Redis"""
    global _redis_client, _last_connection_attempt
    _redis_client = None
    _last_connection_attempt = 0
    return get_redis_client()


# ========== 内存回退存储（Redis不可用时使用）==========
_memory_store: dict = {}


def _mem_save(key: str, value: str, expire_seconds: int):
    _memory_store[key] = {
        "value": value,
        "expires_at": time.time() + expire_seconds
    }


def _mem_get(key: str) -> Optional[str]:
    entry = _memory_store.get(key)
    if not entry:
        return None
    if time.time() > entry["expires_at"]:
        _memory_store.pop(key, None)
        return None
    return entry["value"]


def _mem_delete(key: str):
    _memory_store.pop(key, None)


def _mem_exists(key: str) -> bool:
    return _mem_get(key) is not None


class VerificationCodeStore:
    """验证码存储器(优先使用Redis，降级到内存)"""

    PREFIX = "verify_code:"
    EXPIRE_SECONDS = 300  # 5分钟

    @classmethod
    def save(cls, email: str, code: str, username: str = "", code_type: str = "register"):
        """保存验证码"""
        key = f"{cls.PREFIX}{email}"
        data = json.dumps({
            "code": code,
            "username": username,
            "type": code_type
        })

        client = get_redis_client()
        if client:
            try:
                client.setex(key, cls.EXPIRE_SECONDS, data)
                logger.info(f"✅ 验证码已保存到Redis: {email}, 有效期{cls.EXPIRE_SECONDS}秒")
                return True
            except Exception as e:
                logger.error(f"❌ 保存验证码到Redis失败，降级到内存: {e}")

        _mem_save(key, data, cls.EXPIRE_SECONDS)
        logger.info(f"✅ 验证码已保存到内存: {email}, 有效期{cls.EXPIRE_SECONDS}秒")
        return True

    @classmethod
    def get(cls, email: str) -> dict | None:
        """获取验证码"""
        key = f"{cls.PREFIX}{email}"

        client = get_redis_client()
        if client:
            try:
                data = client.get(key)
                if data:
                    return json.loads(data)
                # Redis中没有，再检查内存（防止Redis重启后验证码丢失）
            except Exception as e:
                logger.error(f"❌ 从Redis获取验证码失败，降级到内存: {e}")

        raw = _mem_get(key)
        if raw:
            return json.loads(raw)
        return None

    @classmethod
    def delete(cls, email: str):
        """删除验证码"""
        key = f"{cls.PREFIX}{email}"

        client = get_redis_client()
        if client:
            try:
                client.delete(key)
            except Exception as e:
                logger.error(f"❌ 从Redis删除验证码失败: {e}")

        _mem_delete(key)
        return True

    @classmethod
    def exists(cls, email: str) -> bool:
        """检查验证码是否存在"""
        key = f"{cls.PREFIX}{email}"

        client = get_redis_client()
        if client:
            try:
                if client.exists(key) > 0:
                    return True
            except Exception as e:
                logger.error(f"❌ 检查Redis验证码失败，降级到内存: {e}")

        return _mem_exists(key)
