# FastAPI/sql_DB/main_DB.py
from datetime import datetime  # ✅ 修正导入
from sqlalchemy import create_engine, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
import os

# 数据库连接配置 - 使用环境变量或默认值
_db_host = os.getenv("DB_HOST", "mysql")
DATABASE_URL = f'mysql+pymysql://root:123456@{_db_host}:3306/enterprise_analysis?charset=utf8mb4'

# 创建引擎
engine = create_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    pool_size=10,
    pool_recycle=3600  # 防止连接超时断开
)


class Base(DeclarativeBase):
    """所有模型类的基类"""

    # 通用字段：创建时间和更新时间
    # 注意：子类如果定义了同名字段会覆盖这里，通常不需要子类再定义
    create_time: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),  # 使用数据库默认值更稳妥
        comment='创建时间'
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        comment='更新时间'
    )


def get_session():
    """依赖注入用的会话生成器"""
    session = Session(bind=engine)
    try:
        yield session
    finally:
        session.close()