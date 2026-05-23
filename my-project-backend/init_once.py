"""
一次性数据初始化脚本 - 执行后自动删除
"""
import hashlib
import os
from datetime import datetime
from sqlalchemy import create_engine, text

_db_host = os.getenv("DB_HOST", "mysql")
DATABASE_URL = f"mysql+pymysql://root:123456@{_db_host}:3306/enterprise_analysis?charset=utf8mb4"

def init_data():
    engine = create_engine(DATABASE_URL, echo=False)
    now = datetime.now()
    
    with engine.connect() as conn:
        # 插入部门
        result = conn.execute(text("SELECT COUNT(*) FROM t_dept"))
        if result.scalar() == 0:
            depts = [("总裁办", "深圳"), ("技术部", "深圳"), ("销售部", "北京"), ("财务部", "上海"), ("人事部", "深圳")]
            for dname, city in depts:
                conn.execute(text("INSERT INTO t_dept (dname, city, create_time, update_time) VALUES (:dname, :city, :create_time, :update_time)"), {"dname": dname, "city": city, "create_time": now, "update_time": now})
            conn.commit()
            print(f"已插入 {len(depts)} 个部门")
        
        # 插入员工
        result = conn.execute(text("SELECT COUNT(*) FROM t_emp"))
        if result.scalar() == 0:
            employees = [
                ("张三", 25000, 5000, "男", 1, True), ("李四", 15000, 3000, "男", 2, True),
                ("王五", 12000, 2000, "女", 2, False), ("赵六", 10000, 1500, "男", 2, False),
                ("孙七", 18000, 4000, "女", 3, True), ("周八", 8000, 1000, "男", 3, False),
                ("吴九", 8000, 1000, "女", 3, False), ("郑十", 12000, 2000, "女", 4, True),
                ("钱一", 7000, 1000, "男", 4, False), ("陈二", 9000, 1500, "女", 5, True),
            ]
            for emp_name, sal, bonus, gender, dept_id, is_manager in employees:
                conn.execute(text("INSERT INTO t_emp (emp_name, sal, bonus, gender, dept_id, is_manager, is_leave, create_time, update_time) VALUES (:emp_name, :sal, :bonus, :gender, :dept_id, :is_manager, 0, :create_time, :update_time)"), {"emp_name": emp_name, "sal": sal, "bonus": bonus, "gender": gender, "dept_id": dept_id, "is_manager": is_manager, "create_time": now, "update_time": now})
            conn.commit()
            print(f"已插入 {len(employees)} 个员工")
        
        # 创建管理员
        result = conn.execute(text("SELECT COUNT(*) FROM t_user WHERE is_admin = 1"))
        if result.scalar() == 0:
            pwd = hashlib.sha256("admin123".encode()).hexdigest()
            conn.execute(text("INSERT INTO t_user (username, password, email, is_admin, is_active, create_time, update_time) VALUES (:username, :password, :email, :is_admin, 1, :create_time, :update_time)"), {"username": "admin", "password": pwd, "email": "admin@example.com", "is_admin": 1, "create_time": now, "update_time": now})
            conn.commit()
            print("已创建管理员: admin / admin123")
    
    print("数据初始化完成，正在删除脚本...")

if __name__ == "__main__":
    init_data()
    import os
    os.remove(__file__)
