#!/usr/bin/env python3
"""
ZhipuAI Web Search MCP Stdio Server
使用智谱AI API 进行网络搜索
遵循 MCP 协议
"""
import sys
import json
import os
import asyncio
import httpx


def get_zhipuai_api_key() -> str:
    """从环境变量获取智谱AI API Key"""
    return os.getenv("ZHIPUAI_API_KEY", "")


async def async_web_search(query: str, count: int = 10) -> dict:
    """
    使用智谱AI API 进行网络搜索
    
    Args:
        query: 搜索关键词
        count: 返回结果数量，默认10条
    
    Returns:
        dict: 搜索结果
    """
    api_key = get_zhipuai_api_key()
    
    if not api_key:
        return {
            "success": False,
            "error": "未配置 ZHIPUAI_API_KEY 环境变量"
        }
    
    url = "https://open.bigmodel.cn/api/paas/v4/tools"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0"
    }
    
    payload = {
        "tool": "web-search",
        "tool_input": {
            "query": query,
            "count": count
        }
    }
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            
            return {
                "success": True,
                "query": query,
                "results": data.get("choices", [{}])[0].get("message", {}).get("content", ""),
                "raw_response": data
            }
    except httpx.HTTPStatusError as e:
        return {
            "success": False,
            "error": f"HTTP错误: {e.response.status_code}",
            "detail": e.response.text
        }
    except httpx.RequestError as e:
        return {
            "success": False,
            "error": f"请求错误: {str(e)}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"未知错误: {str(e)}"
        }


async def async_web_scrape(url: str, target_url: str, query: str = "") -> dict:
    """
    使用智谱AI API 获取网页内容摘要
    
    Args:
        url: API URL
        target_url: 要抓取的网页URL
        query: 提取相关内容的关键词（可选）
    
    Returns:
        dict: 网页内容
    """
    api_key = get_zhipuai_api_key()
    
    if not api_key:
        return {
            "success": False,
            "error": "未配置 ZHIPUAI_API_KEY 环境变量"
        }
    
    api_url = "https://open.bigmodel.cn/api/paas/v4/tools"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0"
    }
    
    tool_input = {"url": target_url}
    if query:
        tool_input["query"] = query
    
    payload = {
        "tool": "web-fetch",
        "tool_input": tool_input
    }
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(api_url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            
            return {
                "success": True,
                "url": target_url,
                "content": data.get("choices", [{}])[0].get("message", {}).get("content", ""),
                "raw_response": data
            }
    except httpx.HTTPStatusError as e:
        return {
            "success": False,
            "error": f"HTTP错误: {e.response.status_code}",
            "detail": e.response.text
        }
    except httpx.RequestError as e:
        return {
            "success": False,
            "error": f"请求错误: {str(e)}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"未知错误: {str(e)}"
        }


def web_search(query: str, count: int = 10) -> dict:
    """同步包装器"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(async_web_search(query, count))


def web_scrape(url: str, query: str = "") -> dict:
    """同步包装器"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(async_web_scrape("https://open.bigmodel.cn/api/paas/v4/tools", url, query))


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
                    "name": "zhipuai-search-mcp",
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
                        "name": "web_search",
                        "description": "使用智谱AI进行网络搜索。适用于查找最新信息、新闻、技术文档等。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "搜索关键词或问题"
                                },
                                "count": {
                                    "type": "integer",
                                    "description": "返回结果数量，默认10条",
                                    "default": 10
                                }
                            },
                            "required": ["query"]
                        }
                    },
                    {
                        "name": "web_scrape",
                        "description": "使用智谱AI获取网页内容摘要。适用于提取特定网页的关键信息。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "url": {
                                    "type": "string",
                                    "description": "网页URL"
                                },
                                "query": {
                                    "type": "string",
                                    "description": "提取相关内容的关键词（可选）"
                                }
                            },
                            "required": ["url"]
                        }
                    }
                ]
            }
        }
    
    elif method == "tools/call":
        tool_name = request.get("params", {}).get("name", "")
        arguments = request.get("params", {}).get("arguments", {})
        
        if tool_name == "web_search":
            result = web_search(
                arguments.get("query", ""),
                arguments.get("count", 10)
            )
        elif tool_name == "web_scrape":
            result = web_scrape(
                arguments.get("url", ""),
                arguments.get("query", "")
            )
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
