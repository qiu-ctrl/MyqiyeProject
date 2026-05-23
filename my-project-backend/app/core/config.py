# app/core/config.py
from pydantic_settings import BaseSettings
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()


def get_database_url() -> str:
    """获取数据库连接URL"""
    raw_url = os.getenv("DATABASE_URL", "postgresql://admin:password123@db:5432/my_ai_db")
    if raw_url.startswith(("postgresql://", "postgresql+psycopg2://")):
        return raw_url
    return "postgresql://admin:password123@db:5432/my_ai_db"


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseSettings):
    """应用配置类"""

    APP_ENV: str = os.getenv("APP_ENV", "development")
    PROJECT_NAME: str = "Lion AI Backend"
    DATABASE_URL: str = get_database_url()

    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

    MILVUS_HOST: str = os.getenv("MILVUS_HOST", "milvus")
    MILVUS_PORT: int = int(os.getenv("MILVUS_PORT", "19530"))

    DASHSCOPE_API_KEY: Optional[str] = os.getenv("DASHSCOPE_API_KEY")
    QWEN_API_KEY: Optional[str] = os.getenv("QWEN_API_KEY")
    QWEN_EMBEDDING_API_KEY: Optional[str] = os.getenv("QWEN_EMBEDDING_API_KEY")
    QWEN_BASE_URL: Optional[str] = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")

    SMTP_SERVER: str = os.getenv("SMTP_SERVER", "smtp.qq.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "465"))
    SMTP_USERNAME: str = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    FROM_EMAIL: str = os.getenv("FROM_EMAIL", "")
    FROM_NAME: str = os.getenv("FROM_NAME", "Lion AI")
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "")
    SMTP_TIMEOUT: int = int(os.getenv("SMTP_TIMEOUT", "15"))
    ALLOW_DEBUG_CODE_FALLBACK: bool = _as_bool(os.getenv("ALLOW_DEBUG_CODE_FALLBACK"), False)

    REDIS_HOST: str = os.getenv("REDIS_HOST", "redis")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD", "")

    class Config:
        case_sensitive = True


settings = Settings()
