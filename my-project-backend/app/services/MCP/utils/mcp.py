from langchain_mcp_adapters.client import MultiServerMCPClient
import json


async def create_mcp_stdio_client(name: str, params: dict):
    """
    创建 MCP Stdio 客户端
    
    Args:
        name: 客户端名称
        params: MCP 服务器参数，包含:
            - command: 命令（如 "python"）
            - args: 参数列表
    
    Returns:
        tuple: (client, tools)
    """
    config = {
        name: {
            "transport": "stdio",
            **params,
        }
    }
    
    print(f"🔧 创建 MCP 客户端: {name}")
    print(f"📦 配置: {json.dumps(params, indent=2)}")
    
    client = MultiServerMCPClient(config)
    tools = await client.get_tools()
    
    print(f"✅ 工具加载完成: {len(tools)} 个工具")
    for tool in tools:
        print(f"   - {tool.name}")
    
    return client, tools


async def get_mcp_tools(name: str, params: dict):
    """
    获取 MCP 工具的便捷函数
    
    Args:
        name: 客户端名称
        params: MCP 服务器参数
    
    Returns:
        list: 工具列表
    """
    client, tools = await create_mcp_stdio_client(name, params)
    return tools
