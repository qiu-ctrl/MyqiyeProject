"""
员工管理系统模型
"""
from app.models.emp_manager.manager import (
    Employee, Dept, IdCard, Role, User
)
from app.models.emp_manager.contact_model import Contact
from app.models.emp_manager.chat_model import Chat

# 导出所有模型
__all__ = [
    'Employee',
    'Dept', 
    'IdCard',
    'Role',
    'User',
    'Contact',
    'Chat'
]
