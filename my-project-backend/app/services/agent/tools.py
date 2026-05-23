"""
Agent 工具 - 直接创建 LangChain 工具
不依赖 MCP 客户端，避免兼容性问题
"""
import json
import re
import io
import sys
import time
import traceback
import asyncio
import os
from decimal import Decimal
from contextlib import redirect_stdout, redirect_stderr
from typing import Any, Dict, List
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker
from langchain_core.tools import tool
from pydantic import BaseModel, Field


# 数据库连接配置
_db_host = os.getenv("DB_HOST", "mysql")
DATABASE_URL = f"mysql+pymysql://root:123456@{_db_host}:3306/enterprise_analysis?charset=utf8mb4"


def get_table_schemas() -> str:
    """获取数据库表结构"""
    engine = create_engine(DATABASE_URL, echo=False)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    try:
        inspector = inspect(session.bind)
        schemas = []
        
        for table_name in inspector.get_table_names():
            columns = inspector.get_columns(table_name)
            col_defs = [f"{col['name']} ({col['type']})" for col in columns]
            
            pk = inspector.get_pk_constraint(table_name)
            pk_cols = ", ".join(pk['constrained_columns']) if pk and pk['constrained_columns'] else "无"
            
            schema_str = f"Table: {table_name}\nColumns: {', '.join(col_defs)}\nPrimary Key: {pk_cols}"
            schemas.append(schema_str)
        
        return "\n\n".join(schemas)
    finally:
        session.close()


def get_dept_employees(dept_name: str = None) -> List[dict]:
    """查询部门员工信息"""
    engine = create_engine(DATABASE_URL, echo=False)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    try:
        if dept_name:
            sql = text("""
                SELECT e.id, e.emp_name, e.sal, e.bonus, d.dname 
                FROM t_emp e 
                LEFT JOIN t_dept d ON e.dept_id = d.id 
                WHERE d.dname = :dept_name
            """)
            result = session.execute(sql, {"dept_name": dept_name})
        else:
            sql = text("""
                SELECT e.id, e.emp_name, e.sal, e.bonus, d.dname 
                FROM t_emp e 
                LEFT JOIN t_dept d ON e.dept_id = d.id
            """)
            result = session.execute(sql)
        
        columns = list(result.keys())
        rows = result.fetchall()
        return [dict(zip(columns, row)) for row in rows]
    finally:
        session.close()


def get_department_managers() -> List[dict]:
    """查询部门经理信息（邮箱）"""
    engine = create_engine(DATABASE_URL, echo=False)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    try:
        # 假设 manager 表存储了经理信息
        sql = text("""
            SELECT m.id, m.manager_name, m.email, d.dname
            FROM t_manager m
            LEFT JOIN t_dept d ON m.dept_id = d.id
        """)
        result = session.execute(sql)
        columns = list(result.keys())
        rows = result.fetchall()
        return [dict(zip(columns, row)) for row in rows]
    except Exception:
        # 如果 manager 表不存在，返回默认邮箱
        return []
    finally:
        session.close()


def get_boss_email() -> str:
    """获取老板邮箱（从通讯录数据库查询）"""
    try:
        engine = create_engine(DATABASE_URL, echo=False)
        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()
        
        try:
            # 从通讯录查询老板邮箱（支持多种匹配方式：备注、姓名等）
            sql = text("""
                SELECT email FROM t_contact 
                WHERE name LIKE '%老板%' 
                   OR name LIKE '%Boss%'
                   OR remark LIKE '%老板%'
                   OR remark LIKE '%Boss%'
                LIMIT 1
            """)
            result = session.execute(sql)
            row = result.fetchone()
            if row and row[0]:
                return row[0]
        finally:
            session.close()
    except Exception as e:
        print(f"查询老板邮箱失败: {e}")
    
    # 回退到环境变量
    import os
    boss_email = os.getenv("BOSS_EMAIL", "boss@example.com")
    return boss_email


@tool
def text_to_sql(question: str) -> str:
    """将自然语言问题转换为 SQL 查询并执行，返回实际查询结果。
    
    Args:
        question: 自然语言问题，如：'各部门平均薪资'、'查询薪资最高的员工'
    
    Returns:
        JSON 格式的查询结果，包含清晰的表格数据展示
    """
    schema_context = get_table_schemas()
    
    system_prompt = f"""你是一个 MySQL 数据库专家。
任务：根据提供的表结构，将用户问题转换为准确的 MySQL SELECT 语句。

数据库表结构：
{schema_context}

表关联关系：
- t_emp(员工表).dept_id → t_dept(部门表).id
- t_id_card(身份证表).emp_id → t_emp(员工表).id

重要说明：
- 员工薪资字段是 sal（decimal类型），奖金字段是 bonus
- 部门名称字段是 dname
- 员工姓名字段是 emp_name
- 部门id字段是 dept_id

约束：
- 仅允许生成 SELECT 语句。严禁生成 INSERT, UPDATE, DELETE、 DROP 等修改性语句。
- 只输出纯 SQL 字符串，不要包含 markdown 标记，不要包含任何解释。
- 如果问题无法转化为查询，返回 "-- 无法回答"。
- 字段名和表名必须严格匹配提供的 Schema。"""
    
    user_prompt = f"""用户问题：{question}

请生成 SQL 查询语句。"""
    
    try:
        from app.services import LLM_QWEN
        response = LLM_QWEN.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        if hasattr(response, 'content'):
            llm_output = response.content.strip()
        elif isinstance(response, str):
            llm_output = response.strip()
        else:
            llm_output = str(response).strip()
        
        # 提取 SQL 语句
        match = re.search(r"```(?:sql)?\s*(.*?)\s*```", llm_output, re.DOTALL | re.IGNORECASE)
        if match:
            generated_sql = match.group(1).strip()
        else:
            # 尝试直接提取 SELECT 语句
            select_lines = []
            for line in llm_output.split('\n'):
                line = line.strip()
                if line.upper().startswith('SELECT'):
                    select_lines.append(line)
                elif select_lines:
                    # 继续收集直到遇到非 SQL 内容
                    if ';' in line or line.upper().startswith('ORDER') or line.upper().startswith('GROUP') or line.upper().startswith('WHERE') or line.upper().startswith('LIMIT') or line.upper().startswith('HAVING') or line.upper().startswith('JOIN'):
                        select_lines.append(line)
                        if ';' in line:
                            break
                    elif line == '' or line.startswith('--'):
                        continue
                    else:
                        select_lines.append(line)
            
            if select_lines:
                generated_sql = ' '.join(select_lines).replace(';', '').strip()
            else:
                generated_sql = llm_output.strip()
        
        # 清理 SQL
        generated_sql = generated_sql.strip('`').strip()
        
        # 检查是否是无效查询
        if not generated_sql or "-- 无法回答" in generated_sql or "无法" in generated_sql[:20]:
            return json.dumps({
                "success": False, 
                "error": "无法将问题转换为有效的 SQL 查询", 
                "question": question
            }, ensure_ascii=False, indent=2)
        
        # 检查是否包含危险关键词
        dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "CREATE"]
        if any(kw in generated_sql.upper() for kw in dangerous_keywords):
            return json.dumps({
                "success": False, 
                "error": "检测到非 SELECT 操作，已拒绝执行", 
                "sql": generated_sql
            }, ensure_ascii=False, indent=2)
        
        # 确保是 SELECT 语句
        if not generated_sql.upper().strip().startswith('SELECT'):
            return json.dumps({
                "success": False, 
                "error": "未找到有效的 SELECT 语句", 
                "question": question
            }, ensure_ascii=False, indent=2)
        
        # 执行 SQL
        engine = create_engine(DATABASE_URL, echo=False)
        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()
        
        try:
            result = session.execute(text(generated_sql))
            columns = list(result.keys())
            rows = result.fetchall()
            data = [dict(zip(columns, row)) for row in rows]
            
            # 转换 Decimal 类型为字符串，确保 JSON 可序列化
            def convert_value(val):
                if isinstance(val, Decimal):
                    return round(float(val), 2)
                return val
            
            for row in data:
                for key in row:
                    row[key] = convert_value(row[key])
            
            # 生成更友好的展示文本
            display_text = ""
            if columns and data:
                display_text = f"查询到 {len(data)} 条结果：\n\n"
                display_text += "| " + " | ".join(columns) + " |\n"
                display_text += "| " + " | ".join(["---"] * len(columns)) + " |\n"
                for row in data:
                    row_values = [str(row.get(col, '')) for col in columns]
                    display_text += "| " + " | ".join(row_values) + " |\n"
            
            return json.dumps({
                "success": True,
                "question": question,
                "sql": generated_sql,
                "count": len(data),
                "columns": columns,
                "data": data,
                "display_text": display_text
            }, ensure_ascii=False, indent=2)
        finally:
            session.close()
            
    except Exception as e:
        return json.dumps({
            "success": False, 
            "error": str(e), 
            "question": question
        }, ensure_ascii=False, indent=2)


@tool
def python_repl(code: str) -> str:
    """执行 Python 代码，支持数据可视化和图表生成。
    
    Args:
        code: Python 代码
    
    Returns:
        JSON 格式的执行结果，包含 stdout、stderr、图片路径列表
    """
    import matplotlib
    matplotlib.use('Agg')  # 使用非交互式后端，避免需要显示器
    import matplotlib.pyplot as plt
    import numpy as np
    
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    
    # 用于存储生成的图片路径
    generated_images = []
    image_markdown = ""  # 用于存储 Markdown 格式的图片引用
    
    result_data = {
        "success": True,
        "stdout": "",
        "stderr": "",
        "error": None,
        "images": [],
        "image_md": ""  # Markdown 格式的图片引用
    }
    
    # 自定义 plt.show() 来保存图片
    original_show = plt.show
    image_counter = [0]  # 使用列表以便在嵌套函数中修改
    
    def custom_show(*args, **kwargs):
        """拦截 plt.show()，自动保存为 Base64"""
        # 生成唯一文件名
        image_counter[0] += 1
        timestamp = int(time.time() * 1000)
        
        # 保存为 Base64
        import base64
        import io as io_module
        buf = io_module.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
        base64_images.append({
            "name": f"chart_{timestamp}_{image_counter[0]}.png",
            "data": img_base64,
            "type": "image/png"
        })
        result_data["stdout"] += f"\n[图片已生成: chart_{timestamp}_{image_counter[0]}.png]\n"
        # 不调用 original_show
    
    plt.show = custom_show
    
    # 自动保存 plt 的函数 - 改为只返回 Base64
    def auto_save_figure(fig, prefix="chart"):
        """自动保存 matplotlib 图表为 Base64"""
        import base64
        import io as io_module
        timestamp = int(time.time() * 1000)
        buf = io_module.BytesIO()
        fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
        filename = f"{prefix}_{timestamp}.png"
        base64_images.append({
            "name": filename,
            "data": img_base64,
            "type": "image/png"
        })
        return filename
    
    # 添加 plt.savefig 函数到代码执行的全局命名空间
    plt_save_func = auto_save_figure
    
    # Base64 图片列表
    base64_images = []
    
    # 添加保存 Base64 的函数
    def save_base64_figure(fig, prefix="chart"):
        """保存图表并返回 Base64 编码"""
        import base64
        import io as io_module
        buf = io_module.BytesIO()
        fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
        base64_images.append({
            "name": f"{prefix}.png",
            "data": img_base64,
            "type": "image/png"
        })
        return img_base64
    
    try:
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            local_vars = {
                "plt_save": plt_save_func,  # 保存到文件的函数
                "save_base64": save_base64_figure,  # 保存为 Base64 的函数
                "to_base64": lambda img: base64.b64encode(img).decode('utf-8') if hasattr(img, 'read') else None
            }
            exec(code, {"__builtins__": __builtins__, "plt": plt, "np": np}, local_vars)
        
        result_data["stdout"] = stdout_capture.getvalue()
        result_data["stderr"] = stderr_capture.getvalue()
        result_data["images"] = generated_images
        result_data["image_md"] = image_markdown
        result_data["base64_images"] = base64_images  # 添加 Base64 图片列表
        
    except SystemExit:
        result_data["success"] = False
        result_data["error"] = "SystemExit - 代码调用了 sys.exit()"
        
    except Exception as e:
        result_data["success"] = False
        result_data["error"] = f"{type(e).__name__}: {str(e)}"
        result_data["traceback"] = traceback.format_exc()
        result_data["stdout"] = stdout_capture.getvalue()
        result_data["stderr"] = stderr_capture.getvalue()
    
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        plt.show = original_show  # 恢复原始 show 函数
        plt.close('all')  # 关闭所有图表，释放内存
    
    return json.dumps(result_data, ensure_ascii=False, indent=2)


class SendEmailInput(BaseModel):
    """发送邮件输入参数"""
    to_email: str = Field(description="收件人邮箱地址")
    subject: str = Field(description="邮件主题")
    content: str = Field(description="邮件内容（支持HTML）")
    attachments: list = Field(default=[], description="附件文件路径列表，如 ['/tmp/chart_123.png']")
    base64_attachments: list = Field(default=[], description="Base64编码的附件列表，格式：[{'name': 'chart.png', 'data': 'base64字符串'}]")


@tool(args_schema=SendEmailInput)
def send_email_tool(to_email: str, subject: str, content: str, attachments: list = None, base64_attachments: list = None) -> str:
    """发送邮件给指定收件人，支持发送图片附件。

    当需要向某人发送信息、报告或通知时使用此工具。
    如果需要发送图表，先用 python_repl 工具生成图表，
    然后将图片路径作为 attachments 参数传入，或将 Base64 数据作为 base64_attachments 传入。

    Args:
        to_email: 收件人邮箱地址
        subject: 邮件主题
        content: 邮件内容，可以是纯文本或HTML格式
        attachments: 附件文件路径列表，如 ['/tmp/chart_123.png']
        base64_attachments: Base64编码的附件列表，如 [{'name': 'chart.png', 'data': 'base64...'}]

    Returns:
        JSON 格式的发送结果
    """
    try:
        from app.services.email_service import send_email_with_attachments
        
        # 过滤存在的文件附件
        valid_attachments = []
        if attachments:
            import os
            for path in attachments:
                if os.path.exists(path):
                    valid_attachments.append(path)
                else:
                    print(f"⚠️ 附件不存在: {path}")
        
        # 处理 Base64 附件：保存为临时文件
        temp_files = []
        if base64_attachments:
            import base64
            import tempfile
            for item in base64_attachments:
                if isinstance(item, dict) and 'name' in item and 'data' in item:
                    try:
                        # 解码 Base64 并保存为临时文件
                        img_data = base64.b64decode(item['data'])
                        temp_path = f"/tmp/{item['name']}"
                        with open(temp_path, 'wb') as f:
                            f.write(img_data)
                        valid_attachments.append(temp_path)
                        temp_files.append(temp_path)
                    except Exception as e:
                        print(f"⚠️ Base64 附件解码失败: {item.get('name')}, 错误: {e}")
        
        all_attachments = valid_attachments if valid_attachments else None
        
        success = send_email_with_attachments(to_email, subject, content, all_attachments)
        
        if success:
            result = {
                "success": True,
                "message": f"邮件已成功发送到 {to_email}",
                "to_email": to_email,
                "subject": subject,
                "attachments_count": len(valid_attachments)
            }
            if valid_attachments:
                result["attachments"] = valid_attachments
            return json.dumps(result, ensure_ascii=False, indent=2)
        else:
            return json.dumps({
                "success": False,
                "error": "邮件发送失败",
                "to_email": to_email
            }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e),
            "to_email": to_email
        }, ensure_ascii=False, indent=2)


@tool
def search_contact(keyword: str) -> str:
    """搜索通讯录中的联系人。

    Args:
        keyword: 搜索关键词，可以是姓名、备注、邮箱

    Returns:
        JSON 格式的搜索结果
    """
    try:
        engine = create_engine(DATABASE_URL, echo=False)
        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()
        
        try:
            sql = text("""
                SELECT id, email, name, remark 
                FROM t_contact 
                WHERE email LIKE :kw 
                   OR name LIKE :kw 
                   OR remark LIKE :kw
                LIMIT 10
            """)
            result = session.execute(sql, {"kw": f"%{keyword}%"})
            columns = list(result.keys())
            rows = result.fetchall()
            data = [dict(zip(columns, row)) for row in rows]
            
            return json.dumps({
                "success": True,
                "keyword": keyword,
                "count": len(data),
                "data": data
            }, ensure_ascii=False, indent=2)
        finally:
            session.close()
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        }, ensure_ascii=False, indent=2)


@tool
def get_all_contacts() -> str:
    """获取通讯录中所有联系人。

    Returns:
        JSON 格式的所有联系人
    """
    try:
        engine = create_engine(DATABASE_URL, echo=False)
        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()
        
        try:
            sql = text("SELECT id, email, name, remark FROM t_contact ORDER BY id")
            result = session.execute(sql)
            columns = list(result.keys())
            rows = result.fetchall()
            data = [dict(zip(columns, row)) for row in rows]
            
            return json.dumps({
                "success": True,
                "count": len(data),
                "data": data
            }, ensure_ascii=False, indent=2)
        finally:
            session.close()
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        }, ensure_ascii=False, indent=2)


def get_all_tools():
    """获取所有可用的工具"""
    tools = [
        text_to_sql,
        python_repl,
        send_email_tool,
        search_contact,
        get_all_contacts,
    ]
    return tools
