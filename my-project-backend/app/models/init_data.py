"""数据库初始化模块

使用 SQLAlchemy 模型自动创建表结构
运行方式：python -m app.models.init_data
"""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

from app.models.main_DB import Base
from app.models.emp_manager import Employee, Dept, IdCard, Role, User

# 从环境变量获取数据库 host，默认使用 docker-compose 服务名
_db_host = os.getenv("DB_HOST", "mysql")
DATABASE_URL = f"mysql+pymysql://root:123456@{_db_host}:3306/enterprise_analysis?charset=utf8mb4"


def init_db_data():
    """初始化数据库表结构和测试数据"""
    engine = create_engine(DATABASE_URL, echo=False)
    
    print("正在创建数据库表结构...")
    # 只创建不存在的表，不删除现有数据
    Base.metadata.create_all(bind=engine, checkfirst=True)
    print("表结构创建完成")
    
    # 确保 t_user 表有必要的列
    with engine.connect() as conn:
        # 检查并添加 is_admin 列
        result = conn.execute(text("SHOW COLUMNS FROM t_user LIKE 'is_admin'"))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE t_user ADD COLUMN is_admin TINYINT(1) DEFAULT 0 COMMENT '是否管理员' AFTER password"))
            conn.commit()
            print("已添加 is_admin 列")
        
        # 检查并添加 email 列
        result = conn.execute(text("SHOW COLUMNS FROM t_user LIKE 'email'"))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE t_user ADD COLUMN email VARCHAR(100) DEFAULT NULL COMMENT '邮箱' AFTER is_admin"))
            conn.commit()
            print("已添加 email 列")
        
        # 修改 password 字段长度（SHA256哈希需要64字符）
        result = conn.execute(text("SHOW COLUMNS FROM t_user LIKE 'password'"))
        row = result.fetchone()
        if row and 'varchar(20)' in str(row):
            conn.execute(text("ALTER TABLE t_user MODIFY COLUMN password VARCHAR(128) NOT NULL COMMENT '密码哈希'"))
            conn.commit()
            print("已修改 password 字段长度")
        
        # 检查并添加 create_time 列及其默认值
        result = conn.execute(text("SHOW COLUMNS FROM t_user LIKE 'create_time'"))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE t_user ADD COLUMN create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'"))
            conn.commit()
            print("已添加 create_time 列")
        else:
            # 确保有默认值
            conn.execute(text("ALTER TABLE t_user MODIFY COLUMN create_time DATETIME DEFAULT CURRENT_TIMESTAMP"))
            conn.commit()
            print("已设置 create_time 默认值")
        
        # 检查并添加 update_time 列及其默认值
        result = conn.execute(text("SHOW COLUMNS FROM t_user LIKE 'update_time'"))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE t_user ADD COLUMN update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'"))
            conn.commit()
            print("已添加 update_time 列")
        
        # 检查并添加 is_active 列
        result = conn.execute(text("SHOW COLUMNS FROM t_user LIKE 'is_active'"))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE t_user ADD COLUMN is_active TINYINT(1) DEFAULT 1 COMMENT '是否激活' AFTER is_admin"))
            conn.commit()
            print("已添加 is_active 列")
        
        # 检查并添加 is_manager 列到 t_emp 表
        result = conn.execute(text("SHOW COLUMNS FROM t_emp LIKE 'is_manager'"))
        if not result.fetchone():
            conn.execute(text("ALTER TABLE t_emp ADD COLUMN is_manager TINYINT(1) DEFAULT 0 COMMENT '是否经理' AFTER dept_id"))
            conn.commit()
            print("已添加 is_manager 列到 t_emp")
    
    # 初始化测试数据
    init_test_data(engine)
    
    print("数据库初始化完成")


def init_test_data(engine):
    """初始化测试数据"""
    from datetime import datetime
    now = datetime.now()
    
    with engine.connect() as conn:
        # 检查是否已有部门数据
        result = conn.execute(text("SELECT COUNT(*) FROM t_dept"))
        dept_count = result.scalar()
        
        if dept_count == 0:
            print("正在插入测试部门数据...")
            # 插入部门（显式传入 create_time）
            depts = [
                ("总裁办", "深圳"),
                ("技术部", "深圳"),
                ("销售部", "北京"),
                ("财务部", "上海"),
                ("人事部", "深圳"),
            ]
            for dname, city in depts:
                conn.execute(text(
                    "INSERT INTO t_dept (dname, city, create_time, update_time) VALUES (:dname, :city, :create_time, :update_time)"
                ), {"dname": dname, "city": city, "create_time": now, "update_time": now})
            conn.commit()
            print(f"已插入 {len(depts)} 个部门")
        
        # 检查是否已有员工数据
        result = conn.execute(text("SELECT COUNT(*) FROM t_emp"))
        emp_count = result.scalar()
        
        if emp_count == 0:
            print("正在插入测试员工数据...")
            # 插入员工（关联到部门，显式传入时间）
            employees = [
                ("张三", 25000, 5000, "男", 1, True),   # 总裁
                ("李四", 15000, 3000, "男", 2, True),   # 技术部经理
                ("王五", 12000, 2000, "女", 2, False),  # 技术部员工
                ("赵六", 10000, 1500, "男", 2, False),  # 技术部员工
                ("孙七", 18000, 4000, "女", 3, True),    # 销售部经理
                ("周八", 8000, 1000, "男", 3, False),    # 销售部员工
                ("吴九", 8000, 1000, "女", 3, False),    # 销售部员工
                ("郑十", 12000, 2000, "女", 4, True),    # 财务部经理
                ("钱一", 7000, 1000, "男", 4, False),    # 财务部员工
                ("陈二", 9000, 1500, "女", 5, True),     # 人事部经理
            ]
            for emp_name, sal, bonus, gender, dept_id, is_manager in employees:
                conn.execute(text(
                    "INSERT INTO t_emp (emp_name, sal, bonus, gender, dept_id, is_manager, is_leave, create_time, update_time) VALUES (:emp_name, :sal, :bonus, :gender, :dept_id, :is_manager, 0, :create_time, :update_time)"
                ), {"emp_name": emp_name, "sal": sal, "bonus": bonus, "gender": gender, "dept_id": dept_id, "is_manager": is_manager, "create_time": now, "update_time": now})
            conn.commit()
            print(f"已插入 {len(employees)} 个员工")
        
        # 检查是否有管理员账号
        result = conn.execute(text("SELECT COUNT(*) FROM t_user WHERE is_admin = 1"))
        admin_count = result.scalar()
        
        if admin_count == 0:
            print("正在创建管理员账号...")
            import hashlib
            admin_password = hashlib.sha256("admin123".encode()).hexdigest()
            conn.execute(text(
                "INSERT INTO t_user (username, password, email, is_admin, is_active, create_time, update_time) VALUES (:username, :password, :email, :is_admin, 1, :create_time, :update_time)"
            ), {"username": "admin", "password": admin_password, "email": "admin@example.com", "is_admin": 1, "create_time": now, "update_time": now})
            conn.commit()
            print("已创建管理员账号: admin / admin123")
        
        # 检查是否有游客账号
        result = conn.execute(text("SELECT COUNT(*) FROM t_user WHERE username = 'guest'"))
        guest_count = result.scalar()
        
        if guest_count == 0:
            print("正在创建游客账号...")
            import hashlib
            guest_password = hashlib.sha256("aaa123456".encode()).hexdigest()
            conn.execute(text(
                "INSERT INTO t_user (username, password, email, is_admin, is_active, create_time, update_time) VALUES (:username, :password, :email, :is_admin, 1, :create_time, :update_time)"
            ), {"username": "guest", "password": guest_password, "email": "2312269286@qq.com", "is_admin": 0, "create_time": now, "update_time": now})
            conn.commit()
            print("已创建游客账号: 2312269286@qq.com / aaa123456")
        
        # 检查是否已有通讯录数据
        result = conn.execute(text("SELECT COUNT(*) FROM t_contact"))
        contact_count = result.scalar()
        
        if contact_count == 0:
            print("正在插入通讯录数据...")
            contacts = [
                ("2312269286@qq.com", "老板", "公司老板"),
                ("zhangsan@example.com", "张三", "技术部负责人"),
                ("lisi@example.com", "李四", "销售部经理"),
                ("wangwu@example.com", "王五", "财务部主管"),
            ]
            for email, name, remark in contacts:
                conn.execute(text(
                    "INSERT INTO t_contact (email, name, remark) VALUES (:email, :name, :remark)"
                ), {"email": email, "name": name, "remark": remark})
            conn.commit()
            print(f"已插入 {len(contacts)} 条通讯录数据")


if __name__ == "__main__":
    init_db_data()
