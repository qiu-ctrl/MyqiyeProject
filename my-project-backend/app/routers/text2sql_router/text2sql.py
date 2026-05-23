# 在 views.py 中引入必要的库
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy import text
import re  # 新增导入
from pydantic import BaseModel  # 👈 1. 导入 BaseModel
from app.models.main_DB import get_session
from app.services import LLM_QWEN
from app.routers.auth_routes import get_current_user

# 创建专门的路由
text2 = APIRouter(prefix='/text2', tags=['AI Text2SQL 实验'])

# 👇 2. 定义一个接收数据的模型
class QuestionRequest(BaseModel):
    question: str

# 辅助函数：获取表结构 (复用之前的逻辑)
def get_table_schemas_for_prompt(session: Session):
    from sqlalchemy import inspect
    inspector = inspect(session.bind)
    schemas = []
    
    # 获取数据库中所有表
    target_tables = inspector.get_table_names()

    for table_name in target_tables:
        columns = inspector.get_columns(table_name)
        col_defs = [f"{col['name']} ({col['type']})" for col in columns]

        # 简单的主键信息
        pk = inspector.get_pk_constraint(table_name)
        pk_cols = ", ".join(pk['constrained_columns']) if pk and pk['constrained_columns'] else "无"

        schema_str = f"Table: {table_name}\nColumns: {', '.join(col_defs)}\nPrimary Key: {pk_cols}"
        schemas.append(schema_str)

    return "\n\n".join(schemas)


@text2.post("/text/", description="自然语言转 SQL 并查询数据")
def ask_database(
        request: QuestionRequest,  # 👈 3. 直接使用模型接收
        session: Session = Depends(get_session),
        current_user: dict = Depends(get_current_user)  # 添加登录验证
):
    """ 
    接收自然语言 -> 调用 LLM 生成 SQL -> 执行 SQL -> 返回结果
    """
    question = request.question
    print(f"✅ [1/6] 收到问题: {question}")
    print(f"👤 当前用户: {current_user['username']} (管理员: {current_user['is_admin']})")

    # 1. 获取数据库 Schema 上下文
    try:
        print("⏳ [2/6] 正在获取数据库表结构...")
        schema_context = get_table_schemas_for_prompt(session)
        print(f"✅ [2/6] 表结构获取完成 (长度: {len(schema_context)})")
    except Exception as e:
        print(f"❌ [ERROR] 获取表结构失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取表结构失败: {str(e)}")

    # 2. 构建 Prompt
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
    - 只输出纯 SQL 字符串，不要包含 markdown 标记（如 ```sql），不要包含任何解释。
    - 如果问题无法转化为查询，返回 "-- 无法回答"。
    - 字段名和表名必须严格匹配提供的 Schema。
    - 查询部门主管时，需要通过 t_dept.leader_id JOIN t_emp。
    """

    user_prompt = f"""
    数据库表结构：
    {schema_context}

    用户问题：{question}

    生成的 SQL：
    """

    generated_sql = ""

    try:
        response = LLM_QWEN.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ])
        # 🔥 唯一且正确的提取逻辑
        if hasattr(response, 'content'):
            generated_sql = response.content.strip()
        elif isinstance(response, str):
            generated_sql = response.strip()
        else:
            generated_sql = str(response).strip()

        # 👇 只保留这一个打印，确认提取结果
        print(f"✅ [提取后] 纯净 SQL: {generated_sql}")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI 服务调用失败：{str(e)}")

    # 🔴 关键优化：使用正则提取 SQL，防止 Markdown 或多余文本干扰
    # 匹配 ```sql ... ``` 或 ``` ... ``` 中的内容
    match = re.search(r"```(?:sql)?\s*(.*?)\s*```", generated_sql, re.DOTALL | re.IGNORECASE)
    if match:
        generated_sql = match.group(1).strip()
    else:
        # 如果没有 markdown 块，尝试去除首尾空白，并检查是否包含非 SQL 的废话
        # 简单策略：如果包含中文解释且没有 SELECT，可能有问题，但先保留原样让后面检查
        generated_sql = generated_sql.strip()

    # 3. 基础校验
    if not generated_sql:
        raise HTTPException(status_code=400, detail="AI 未生成任何内容")

    if generated_sql.startswith("-- 无法回答") or "无法回答" in generated_sql:
        raise HTTPException(status_code=400, detail="AI 认为该问题无法转换为 SQL 查询")

    # 4. 安全检查 & 执行
    if "SELECT" not in generated_sql.upper():
        raise HTTPException(
            status_code=400,
            detail=f"AI 生成的不是查询语句 (必须包含 SELECT): {generated_sql[:100]}..."
        )

    # 二次防御：检查危险关键字
    dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE"]
    # 简单的单词边界检查会更安全，但这里用包含检查作为第一道防线
    if any(kw in generated_sql.upper() for kw in dangerous_keywords):
        raise HTTPException(status_code=403, detail="检测到危险 SQL 操作，已拦截")
    # 👇【新增】在控制台打印最终要执行的 SQL，方便调试
    print("=" * 50)
    print(f"🤖 [AI 生成的 SQL]:\n{generated_sql}")
    print("=" * 50)
    try:
        # 执行 SQL
        result = session.execute(text(generated_sql))
        columns = [key for key in result.keys()]
        rows = result.fetchall()

        # 将结果转换为列表字典格式
        data = [dict(zip(columns, row)) for row in rows]

        return {
            "question": question,
            "generated_sql": generated_sql,
            "count": len(data),
            "data": data
        }
    except Exception as e:
        # 增强错误信息：把 SQL 也打印出来方便调试
        error_msg = str(e)
        # 如果是 SQLAlchemy 包装的错误，尝试 unwrap 原始数据库错误
        if hasattr(e, 'orig'):
            error_msg = str(e.orig)

        raise HTTPException(
            status_code=400,
            detail=f"SQL 执行失败: {error_msg}\n\n生成的 SQL: {generated_sql}"
        )