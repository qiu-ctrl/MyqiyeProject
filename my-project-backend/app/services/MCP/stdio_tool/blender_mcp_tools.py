"""
MCP 工具入口 - 注册所有 MCP 工具（异步调用）
"""
from app.services.MCP.utils.mcp import create_mcp_stdio_client
import os


# 获取项目根目录
def get_project_root():
    """获取项目根目录"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_dir))))


async def get_stdio_text_to_sql_mcp_tools():
    """获取 Text2SQL MCP 工具"""
    project_root = get_project_root()
    mcp_script = os.path.join(project_root, "app", "services", "MCP", "stdio", "mcp_server.py")
    
    params = {
        "command": "python",
        "args": [mcp_script]
    }
    
    client, tools = await create_mcp_stdio_client("text2sql_mcp", params)
    
    return client, tools


async def get_stdio_python_repl_mcp_tools():
    """获取 PythonREPL MCP 工具"""
    project_root = get_project_root()
    mcp_script = os.path.join(project_root, "app", "services", "MCP", "stdio", "python_repl_mcp.py")
    
    params = {
        "command": "python",
        "args": [mcp_script]
    }
    
    client, tools = await create_mcp_stdio_client("python_repl_mcp", params)
    
    return client, tools


async def get_stdio_file_tools_mcp_tools():
    """获取文件管理 MCP 工具"""
    project_root = get_project_root()
    mcp_script = os.path.join(project_root, "app", "services", "MCP", "stdio", "file_tools_mcp.py")
    
    params = {
        "command": "python",
        "args": [mcp_script]
    }
    
    client, tools = await create_mcp_stdio_client("file_tools_mcp", params)
    
    return client, tools


async def get_stdio_zhipuai_search_mcp_tools():
    """获取智谱AI搜索 MCP 工具"""
    project_root = get_project_root()
    mcp_script = os.path.join(project_root, "app", "services", "MCP", "stdio", "zhipuai_search_mcp.py")
    
    params = {
        "command": "python",
        "args": [mcp_script]
    }
    
    client, tools = await create_mcp_stdio_client("zhipuai_search_mcp", params)
    
    return client, tools


async def get_all_stdio_mcp_tools():
    """获取所有 stdio MCP 工具"""
    tools = []
    clients = []
    
    # Text2SQL
    client, text2sql_tools = await get_stdio_text_to_sql_mcp_tools()
    clients.append(client)
    tools.extend(text2sql_tools)
    
    # PythonREPL
    client, python_repl_tools = await get_stdio_python_repl_mcp_tools()
    clients.append(client)
    tools.extend(python_repl_tools)
    
    # FileTools
    client, file_tools = await get_stdio_file_tools_mcp_tools()
    clients.append(client)
    tools.extend(file_tools)
    
    # ZhipuAI Search
    client, search_tools = await get_stdio_zhipuai_search_mcp_tools()
    clients.append(client)
    tools.extend(search_tools)
    
    return clients, tools
