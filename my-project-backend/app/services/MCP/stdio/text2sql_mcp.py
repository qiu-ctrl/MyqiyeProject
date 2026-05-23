#!/usr/bin/env python3
"""
Text2SQL MCP 工具
提供自然语言转 SQL 查询功能
"""
import sys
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


def query_database(question: str, api_key: str = None) -> dict:
    """
    自然语言转 SQL 并执行查询
    
    Args:
        question: 自然语言问题
        api_key: 可选的 API Key
    
    Returns:
        dict: 包含 SQL 和查询结果的字典
    """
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
        
        # 提取 SQL
        match = re.search(r"```(?:sql)?\s*(.*?)\s*```", generated_sql, re.DOTALL | re.IGNORECASE)
        if match:
            generated_sql = match.group(1).strip()
        else:
            generated_sql = generated_sql.strip()
        
        # 安全检查
        if not generated_sql or generated_sql.startswith("-- 无法回答"):
            return {"success": False, "error": "无法将问题转换为 SQL 查询", "question": question}
        
        if "SELECT" not in generated_sql.upper():
            return {"success": False, "error": "生成的不是 SELECT 查询语句", "sql": generated_sql}
        
        dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE"]
        if any(kw in generated_sql.upper() for kw in dangerous_keywords):
            return {"success": False, "error": "检测到危险 SQL 操作", "sql": generated_sql}
        
        # 执行查询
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


def main():
    """MCP 工具入口"""
    try:
        # 从 stdin 读取输入
        input_data = json.loads(sys.stdin.read())
        
        # 解析参数
        if "params" in input_data:
            question = input_data["params"].get("question", "")
        elif "arguments" in input_data:
            question = input_data["arguments"].get("question", "")
        else:
            question = input_data.get("question", "")
        
        result = query_database(question)
        
        # 输出 JSON 结果
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    except Exception as e:
        print(json.dumps({"success": False, "error": str(e)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
