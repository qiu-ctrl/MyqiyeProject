from typing import List, Optional
from datetime import datetime
from sqlalchemy import String, DECIMAL, Boolean, ForeignKey, Column, Table, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from decimal import Decimal
from app.models.main_DB import Base


class Dept(Base):
    """部门的模型类"""
    __tablename__ = 't_dept'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    dname: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, comment='部门名称')
    city: Mapped[str] = mapped_column(String(50), nullable=False, comment='所在城市')
    pid: Mapped[Optional[int]] = mapped_column(ForeignKey('t_dept.id'), nullable=True, comment='上级部门ID')
    create_time: Mapped[datetime] = mapped_column(default=datetime.now, comment='创建时间')
    update_time: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联属性
    emp_list: Mapped[List['Employee']] = relationship(back_populates='dept')
    children: Mapped[List['Dept']] = relationship(back_populates='parent', remote_side=[id], foreign_keys=[pid])
    parent: Mapped[Optional['Dept']] = relationship(back_populates='children', foreign_keys=[pid])


class Employee(Base):
    """员工模型类"""
    __tablename__ = 't_emp'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    emp_name: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, comment='员工姓名')
    sal: Mapped[Optional[Decimal]] = mapped_column(DECIMAL(10, 2), nullable=True, comment='薪资')
    bonus: Mapped[int] = mapped_column(default=0, comment='奖金')
    is_leave: Mapped[bool] = mapped_column(Boolean, default=False, comment='是否离职')
    gender: Mapped[str] = mapped_column(String(10), nullable=False, comment='性别')
    dept_id: Mapped[Optional[int]] = mapped_column(ForeignKey('t_dept.id'), nullable=True, comment='部门ID')
    create_time: Mapped[datetime] = mapped_column(default=datetime.now, comment='创建时间')
    update_time: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联属性
    dept: Mapped[Optional['Dept']] = relationship(back_populates='emp_list')
    idc: Mapped[Optional['IdCard']] = relationship(back_populates='emp')


class IdCard(Base):
    """身份证模型类"""
    __tablename__ = 't_id_card'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    card_number: Mapped[str] = mapped_column(String(18), unique=True, nullable=False, comment='身份证号')
    origin: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, comment='籍贯')
    emp_id: Mapped[int] = mapped_column(ForeignKey('t_emp.id'), nullable=False, comment='员工ID')
    create_time: Mapped[datetime] = mapped_column(default=datetime.now, comment='创建时间')
    update_time: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联属性
    emp: Mapped['Employee'] = relationship(back_populates='idc')


# 用户角色关联表
t_user_role = Table(
    't_user_role',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('t_user.id'), primary_key=True),
    Column('role_id', Integer, ForeignKey('t_role.id'), primary_key=True)
)


class Role(Base):
    """角色模型类"""
    __tablename__ = 't_role'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, comment='角色名称')
    create_time: Mapped[datetime] = mapped_column(default=datetime.now, comment='创建时间')
    update_time: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联属性
    users: Mapped[Optional[List['User']]] = relationship(secondary=t_user_role, back_populates='roles')


class User(Base):
    """用户模型类"""
    __tablename__ = 't_user'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, comment='用户名')
    password: Mapped[str] = mapped_column(String(128), nullable=False, comment='密码哈希')
    is_admin: Mapped[Optional[bool]] = mapped_column(Boolean, default=False, comment='是否管理员')
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment='是否激活')
    email: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, comment='邮箱')
    create_time: Mapped[datetime] = mapped_column(default=datetime.now, comment='创建时间')
    update_time: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联属性
    roles: Mapped[Optional[List['Role']]] = relationship(secondary=t_user_role, back_populates='users')
