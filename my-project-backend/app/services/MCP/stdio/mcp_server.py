#!/usr/bin/env python3
"""
MCP Stdio Server - 注册所有 MCP 工具
"""
import sys
import os

# 添加项目根目录到 Python 路径
script_dir = os.path.dirname(os.path.abspath(__file__))
# 向上两级到 app 目录，再向上一级到项目根目录
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(script_dir))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import json
import re
import os
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker

# 数据库连接配置
_db_host = os.getenv("DB_HOST", "mysql")
DATABASE_URL = f"mysql+pymysql://root:123456@{_db_host}:3306/enterprise_analysis?charset=utf8mb4"


def get_table_schemas():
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


def text_to_sql(question: str) -> dict:
    """自然语言转 SQL"""
    from app.services import LLM_QWEN
    
    schema_context = get_table_schemas()
    
    system_prompt = """
你是一个 MySQL 数据库专家。
任务：根据提供的表结构，将用户问题转换为准确的 MySQL SELECT 语句。

表关联关系：
- t_emp(员工表).dept_id → t_dept(部门表).id
- t_dept(部门表).leader_id → t_emp(员工表).id (部门主管)
- t_id_card(身份证表).emp_id → t_emp(员工表).id
- t_user_role(用户角色表).user_id → t_user(用户表).id
- t_user_role(用户角色表).role_id → t_role(角色表).id

约束：
- 仅允许生成 SELECT 语句。严禁生成 INSERT, UPDATE, DELETE, DROP 等修改性语句。
- 只输出纯 SQL 字符串，不要包含 markdown 标记，不要包含任何解释。
- 如果问题无法转化为查询，返回 "-- 无法回答"。
- 字段名和表名必须严格匹配提供的 Schema。
"""
    
    user_prompt = f"""
数据库表结构：
{schema_context}

用户问题：{question}

生成的 SQL：
"""
    
    try:
        response = LLM_QWEN.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        
        if hasattr(response, 'content'):
            generated_sql = response.content.strip()
        elif isinstance(response, str):
            generated_sql = response.strip()
        else:
            generated_sql = str(response).strip()
        
        match = re.search(r"```(?:sql)?\s*(.*?)\s*```", generated_sql, re.DOTALL | re.IGNORECASE)
        if match:
            generated_sql = match.group(1).strip()
        else:
            generated_sql = generated_sql.strip()
        
        if not generated_sql or generated_sql.startswith("-- 无法回答"):
            return {"success": False, "error": "无法将问题转换为 SQL 查询", "question": question}
        
        if "SELECT" not in generated_sql.upper():
            return {"success": False, "error": "生成的不是 SELECT 查询语句", "sql": generated_sql}
        
        dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE"]
        if any(kw in generated_sql.upper() for kw in dangerous_keywords):
            return {"success": False, "error": "检测到危险 SQL 操作", "sql": generated_sql}
        
        engine = create_engine(DATABASE_URL, echo=False)
        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()
        
        try:
            result = session.execute(text(generated_sql))
            columns = [key for key in result.keys()]
            rows = result.fetchall()
            data = [dict(zip(columns, row)) for row in rows]
            
            return {
                "success": True,
                "question": question,
                "sql": generated_sql,
                "count": len(data),
                "data": data
            }
        finally:
            session.close()
            
    except Exception as e:
        return {"success": False, "error": str(e), "question": question}


def execute_python(code: str) -> dict:
    """执行 Python 代码"""
    import sys
    import io
    import traceback
    from contextlib import redirect_stdout, redirect_stderr
    
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    
    result_data = {
        "success": True,
        "stdout": "",
        "stderr": "",
        "error": None,
        "return_value": None
    }
    
    try:
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            local_vars = {}
            exec_result = exec(code, local_vars)
        
        result_data["stdout"] = stdout_capture.getvalue()
        result_data["stderr"] = stderr_capture.getvalue()
        
    except SystemExit:
        result_data["success"] = False
        result_data["error"] = "SystemExit - 代码调用了 sys.exit()"
        result_data["stdout"] = stdout_capture.getvalue()
        result_data["stderr"] = stderr_capture.getvalue()
        
    except Exception as e:
        result_data["success"] = False
        result_data["error"] = f"{type(e).__name__}: {str(e)}"
        result_data["traceback"] = traceback.format_exc()
        result_data["stdout"] = stdout_capture.getvalue()
        result_data["stderr"] = stderr_capture.getvalue()
    
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr
    
    return result_data


def handle_request(request: dict) -> dict:
    """处理 MCP 请求"""
    method = request.get("method", "")
    request_id = request.get("id")
    
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "text2sql-mcp-server",
                    "version": "1.0.0"
                }
            }
        }
    
    elif method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "tools": [
                    {
                        "name": "text_to_sql",
                        "description": "将自然语言问题转换为 SQL 查询并执行。适用于数据库查询场景。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "question": {
                                    "type": "string",
                                    "description": "自然语言问题，如：'工资最高的是谁，哪个部门的'"
                                }
                            },
                            "required": ["question"]
                        }
                    },
                    {
                        "name": "python_repl",
                        "description": "执行 Python 代码。用于计算、数据处理、字符串操作等。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "code": {
                                    "type": "string",
                                    "description": "Python 代码"
                                }
                            },
                            "required": ["code"]
                        }
                    }
                ]
            }
        }
    
    elif method == "tools/call":
        tool_name = request.get("params", {}).get("name", "")
        arguments = request.get("params", {}).get("arguments", {})
        
        if tool_name == "text_to_sql":
            result = text_to_sql(arguments.get("question", ""))
        elif tool_name == "python_repl":
            result = execute_python(arguments.get("code", ""))
        else:
            result = {"success": False, "error": f"Unknown tool: {tool_name}"}
        
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(result, ensure_ascii=False, indent=2)
                    }
                ]
            }
        }
    
    elif method == "notifications/initialized":
        return None
    
    return None


def main():
    """MCP Stdio Server 主循环"""
    while True:
        try:
            line = sys.stdin.readline()
            if not line:
                break
            
            request = json.loads(line.strip())
            response = handle_request(request)
            
            if response:
                print(json.dumps(response, ensure_ascii=False), flush=True)
                
        except json.JSONDecodeError:
            continue
        except Exception as e:
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32603, "message": str(e)}
            }
            print(json.dumps(error_response, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
