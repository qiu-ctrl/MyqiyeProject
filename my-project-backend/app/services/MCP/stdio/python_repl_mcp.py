#!/usr/bin/env python3
"""
Python REPL MCP Stdio Server
遵循 MCP 协议
"""
import sys
import json
import traceback
import io
from contextlib import redirect_stdout, redirect_stderr


def execute_python(code: str) -> dict:
    """执行 Python 代码"""
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    
    result_data = {
        "success": True,
        "stdout": "",
        "stderr": "",
        "error": None
    }
    
    try:
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            local_vars = {}
            exec(code, {"__builtins__": __builtins__}, local_vars)
        
        result_data["stdout"] = stdout_capture.getvalue()
        result_data["stderr"] = stderr_capture.getvalue()
        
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
                    "name": "python-repl-mcp",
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
                        "name": "python_repl",
                        "description": "执行 Python 代码。用于计算、数据处理、字符串操作等。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "code": {
                                    "type": "string",
                                    "description": "要执行的 Python 代码"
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
        
        if tool_name == "python_repl":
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
