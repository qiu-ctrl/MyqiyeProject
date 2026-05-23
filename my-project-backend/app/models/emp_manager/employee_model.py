# employee_model.py
from datetime import datetime
import enum
from typing import Optional
from sqlalchemy import String, DECIMAL, Boolean, insert, select, text, update, delete, and_, or_, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, sessionmaker, relationship
from decimal import Decimal
from FastAPI.sql_DB.main_DB import Base, engine

# # 在文件顶部导入
from typing import TYPE_CHECKING
# 【关键修改 1】只在类型检查时导入，运行时不导入，打破循环
if TYPE_CHECKING:
    from FastAPI.sql_DB.emp_manager.manager import Dept, IdCard

class Employee(Base):
    """员工的模型类"""

    __tablename__ = 't_emp'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    #name='emp_name'别名
    name: Mapped[str] = mapped_column(String(40), name='emp_name', unique=True, nullable=False)

    # DECIMAL: precision=10 总位数，scale=2 小数点后位数
    sal: Mapped[Decimal] = mapped_column(DECIMAL(precision=10, scale=2), nullable=True, comment='员工薪资')

    bonus: Mapped[int] = mapped_column(default=0, comment='员工的津贴和奖金')

    is_leave: Mapped[bool] = mapped_column(Boolean, default=False, comment='员工是否离职，True代表已离职')

    gender: Mapped[str] = mapped_column(comment='员工性别')

    # 和部门表关联的外键
    dept_id: Mapped[Optional[int]] = mapped_column(ForeignKey('t_dept.id'))

    # 定义一个关联属性：该员工所属的部门
    dept: Mapped[Optional['Dept']] = relationship(back_populates='emp_list')

    # 定义一个和身份证关联的属性: idc
    idc: Mapped[Optional['IdCard']] = relationship(back_populates='emp')


    def __str__(self):
        return f'{self.name}, {self.gender.value}, {self.sal}, {self.bonus}'
