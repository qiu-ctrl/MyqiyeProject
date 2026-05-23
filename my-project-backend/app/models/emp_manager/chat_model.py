"""
对话管理模型
"""
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from app.models.main_DB import Base


class Chat(Base):
    """对话会话"""
    __tablename__ = "t_chat"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, comment="用户ID")
    title = Column(String(200), nullable=True, comment="对话标题")
    thread_id = Column(String(100), unique=True, nullable=False, comment="线程ID（用于记忆）")
    create_time = Column(DateTime, default=func.now(), comment="创建时间")
    update_time = Column(DateTime, default=func.now(), onupdate=func.now(), comment="更新时间")
