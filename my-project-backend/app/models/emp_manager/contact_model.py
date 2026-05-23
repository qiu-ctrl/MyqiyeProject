"""
通讯录模型
"""
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from app.models.main_DB import Base


class Contact(Base):
    """通讯录"""
    __tablename__ = "t_contact"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(100), nullable=False, comment="邮箱")
    name = Column(String(50), nullable=True, comment="姓名/备注")
    remark = Column(String(200), nullable=True, comment="备注")
    create_time = Column(DateTime, default=func.now(), comment="创建时间")
    update_time = Column(DateTime, default=func.now(), onupdate=func.now(), comment="更新时间")
