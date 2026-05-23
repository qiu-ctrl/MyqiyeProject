"""
MCP 工具集合 - 从 stdio server 获取工具（异步调用）
"""
import os
import sys

# 获取当前文件所在目录
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(CURRENT_DIR))))


async def get_mcp_text2sql_tools():
    """获取 Text2SQL MCP 工具"""
    from app.services.MCP.utils.mcp import create_mcp_stdio_client
    
    # MCP server 路径
    mcp_script = os.path.join(PROJECT_ROOT, "app", "services", "MCP", "stdio", "mcp_server.py")
    
    params = {
        "command": "python",
        "args": [mcp_script]
    }
    
    client, tools = await create_mcp_stdio_client("text2sql_mcp", params)
    
    return client, tools


async def get_mcp_python_repl_tools():
    """获取 PythonREPL MCP 工具"""
    from app.services.MCP.utils.mcp import create_mcp_stdio_client
    
    mcp_script = os.path.join(PROJECT_ROOT, "app", "services", "MCP", "stdio", "python_repl_mcp.py")
    
    params = {
        "command": "python",
        "args": [mcp_script]
    }
    
    client, tools = await create_mcp_stdio_client("python_repl_mcp", params)
    
    return client, tools


async def get_mcp_file_tools():
    """获取文件管理 MCP 工具"""
    from app.services.MCP.utils.mcp import create_mcp_stdio_client
    
    mcp_script = os.path.join(PROJECT_ROOT, "app", "services", "MCP", "stdio", "file_tools_mcp.py")
    
    params = {
        "command": "python",
        "args": [mcp_script]
    }
    
    client, tools = await create_mcp_stdio_client("file_tools_mcp", params)
    
    return client, tools


async def get_mcp_zhipuai_search_tools():
    """获取智谱AI搜索 MCP 工具"""
    from app.services.MCP.utils.mcp import create_mcp_stdio_client
    
    mcp_script = os.path.join(PROJECT_ROOT, "app", "services", "MCP", "stdio", "zhipuai_search_mcp.py")
    
    params = {
        "command": "python",
        "args": [mcp_script]
    }
    
    client, tools = await create_mcp_stdio_client("zhipuai_search_mcp", params)
    
    return client, tools


async def get_all_mcp_tools():
    """获取所有 MCP 工具"""
    tools = []
    clients = []
    
    # Text2SQL
    client, text2sql_tools = await get_mcp_text2sql_tools()
    clients.append(client)
    tools.extend(text2sql_tools)
    
    # PythonREPL
    client, python_repl_tools = await get_mcp_python_repl_tools()
    clients.append(client)
    tools.extend(python_repl_tools)
    
    # FileTools
    client, file_tools = await get_mcp_file_tools()
    clients.append(client)
    tools.extend(file_tools)
    
    # ZhipuAI Search
    client, search_tools = await get_mcp_zhipuai_search_tools()
    clients.append(client)
    tools.extend(search_tools)
    
    return clients, tools
