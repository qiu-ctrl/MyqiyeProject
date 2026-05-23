#!/usr/bin/env python3
"""
File Tools MCP Stdio Server
提供文件管理和 Shell 操作工具
遵循 MCP 协议
"""
import sys
import json
import os
import shutil
from pathlib import Path
from typing import Optional, List

# 文件根目录
FILE_ROOT_DIR = r"H:\AI 自动化工作流"


def list_directory(path: str = "") -> dict:
    """列出目录内容"""
    try:
        target_path = os.path.join(FILE_ROOT_DIR, path) if path else FILE_ROOT_DIR
        
        if not os.path.exists(target_path):
            return {"success": False, "error": f"路径不存在: {target_path}"}
        
        if not os.path.isdir(target_path):
            return {"success": False, "error": f"不是有效目录: {target_path}"}
        
        items = []
        for item in os.listdir(target_path):
            item_path = os.path.join(target_path, item)
            stat = os.stat(item_path)
            items.append({
                "name": item,
                "type": "directory" if os.path.isdir(item_path) else "file",
                "size": stat.st_size,
                "modified": stat.st_mtime
            })
        
        return {
            "success": True,
            "path": target_path,
            "relative_path": path,
            "items": items,
            "count": len(items)
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def read_file(file_path: str) -> dict:
    """读取文件内容"""
    try:
        target_path = os.path.join(FILE_ROOT_DIR, file_path)
        
        if not os.path.exists(target_path):
            return {"success": False, "error": f"文件不存在: {target_path}"}
        
        if not os.path.isfile(target_path):
            return {"success": False, "error": f"不是有效文件: {target_path}"}
        
        with open(target_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return {
            "success": True,
            "file_path": target_path,
            "relative_path": file_path,
            "content": content,
            "size": len(content)
        }
    except UnicodeDecodeError:
        try:
            with open(target_path, 'r', encoding='gbk') as f:
                content = f.read()
            return {
                "success": True,
                "file_path": target_path,
                "relative_path": file_path,
                "content": content,
                "encoding": "gbk",
                "size": len(content)
            }
        except Exception as e:
            return {"success": False, "error": f"无法读取文件(编码问题): {str(e)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def write_file(file_path: str, content: str) -> dict:
    """写入文件内容"""
    try:
        target_path = os.path.join(FILE_ROOT_DIR, file_path)
        
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        
        with open(target_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return {
            "success": True,
            "file_path": target_path,
            "relative_path": file_path,
            "bytes_written": len(content)
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def delete_file(file_path: str) -> dict:
    """删除文件"""
    try:
        target_path = os.path.join(FILE_ROOT_DIR, file_path)
        
        if not os.path.exists(target_path):
            return {"success": False, "error": f"文件不存在: {target_path}"}
        
        if os.path.isdir(target_path):
            shutil.rmtree(target_path)
        else:
            os.remove(target_path)
        
        return {
            "success": True,
            "deleted_path": target_path,
            "relative_path": file_path
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def copy_file(source: str, destination: str) -> dict:
    """复制文件或目录"""
    try:
        src_path = os.path.join(FILE_ROOT_DIR, source)
        dst_path = os.path.join(FILE_ROOT_DIR, destination)
        
        if not os.path.exists(src_path):
            return {"success": False, "error": f"源路径不存在: {src_path}"}
        
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        
        if os.path.isdir(src_path):
            shutil.copytree(src_path, dst_path)
        else:
            shutil.copy2(src_path, dst_path)
        
        return {
            "success": True,
            "source": src_path,
            "destination": dst_path
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def move_file(source: str, destination: str) -> dict:
    """移动文件或目录"""
    try:
        src_path = os.path.join(FILE_ROOT_DIR, source)
        dst_path = os.path.join(FILE_ROOT_DIR, destination)
        
        if not os.path.exists(src_path):
            return {"success": False, "error": f"源路径不存在: {src_path}"}
        
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        shutil.move(src_path, dst_path)
        
        return {
            "success": True,
            "source": src_path,
            "destination": dst_path
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def search_files(pattern: str, search_path: str = "") -> dict:
    """搜索文件"""
    try:
        target_path = os.path.join(FILE_ROOT_DIR, search_path) if search_path else FILE_ROOT_DIR
        
        if not os.path.exists(target_path):
            return {"success": False, "error": f"搜索路径不存在: {target_path}"}
        
        results = []
        pattern_lower = pattern.lower()
        
        for root, dirs, files in os.walk(target_path):
            for filename in files:
                if pattern_lower in filename.lower():
                    full_path = os.path.join(root, filename)
                    rel_path = os.path.relpath(full_path, FILE_ROOT_DIR)
                    results.append({
                        "name": filename,
                        "path": rel_path,
                        "full_path": full_path
                    })
        
        return {
            "success": True,
            "pattern": pattern,
            "search_path": target_path,
            "results": results,
            "count": len(results)
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_file_info(file_path: str) -> dict:
    """获取文件信息"""
    try:
        target_path = os.path.join(FILE_ROOT_DIR, file_path)
        
        if not os.path.exists(target_path):
            return {"success": False, "error": f"路径不存在: {target_path}"}
        
        stat = os.stat(target_path)
        
        return {
            "success": True,
            "file_path": target_path,
            "relative_path": file_path,
            "type": "directory" if os.path.isdir(target_path) else "file",
            "size": stat.st_size,
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
            "accessed": stat.st_atime
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def create_directory(dir_path: str) -> dict:
    """创建目录"""
    try:
        target_path = os.path.join(FILE_ROOT_DIR, dir_path)
        os.makedirs(target_path, exist_ok=True)
        
        return {
            "success": True,
            "directory_path": target_path,
            "relative_path": dir_path
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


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
                    "name": "file-tools-mcp",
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
                        "name": "list_directory",
                        "description": "列出目录内容。用于查看文件夹中的文件和子文件夹。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "path": {
                                    "type": "string",
                                    "description": "相对路径（如 'docs' 或 'docs/subfolder'），为空则列出根目录"
                                }
                            }
                        }
                    },
                    {
                        "name": "read_file",
                        "description": "读取文件内容。用于查看文本文件的内容。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "文件相对路径（如 'readme.txt' 或 'docs/notes.md'）"
                                }
                            },
                            "required": ["file_path"]
                        }
                    },
                    {
                        "name": "write_file",
                        "description": "写入文件内容。用于创建新文件或覆盖已有文件。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "文件相对路径"
                                },
                                "content": {
                                    "type": "string",
                                    "description": "文件内容"
                                }
                            },
                            "required": ["file_path", "content"]
                        }
                    },
                    {
                        "name": "delete_file",
                        "description": "删除文件或目录。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "要删除的文件或目录相对路径"
                                }
                            },
                            "required": ["file_path"]
                        }
                    },
                    {
                        "name": "copy_file",
                        "description": "复制文件或目录。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "source": {
                                    "type": "string",
                                    "description": "源文件或目录相对路径"
                                },
                                "destination": {
                                    "type": "string",
                                    "description": "目标路径"
                                }
                            },
                            "required": ["source", "destination"]
                        }
                    },
                    {
                        "name": "move_file",
                        "description": "移动文件或目录。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "source": {
                                    "type": "string",
                                    "description": "源文件或目录相对路径"
                                },
                                "destination": {
                                    "type": "string",
                                    "description": "目标路径"
                                }
                            },
                            "required": ["source", "destination"]
                        }
                    },
                    {
                        "name": "search_files",
                        "description": "搜索文件。按文件名关键词搜索文件。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "pattern": {
                                    "type": "string",
                                    "description": "搜索关键词"
                                },
                                "search_path": {
                                    "type": "string",
                                    "description": "搜索范围目录，默认为根目录"
                                }
                            },
                            "required": ["pattern"]
                        }
                    },
                    {
                        "name": "get_file_info",
                        "description": "获取文件或目录的详细信息。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "文件或目录相对路径"
                                }
                            },
                            "required": ["file_path"]
                        }
                    },
                    {
                        "name": "create_directory",
                        "description": "创建目录。",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "dir_path": {
                                    "type": "string",
                                    "description": "要创建的目录相对路径"
                                }
                            },
                            "required": ["dir_path"]
                        }
                    }
                ]
            }
        }
    
    elif method == "tools/call":
        tool_name = request.get("params", {}).get("name", "")
        arguments = request.get("params", {}).get("arguments", {})
        
        if tool_name == "list_directory":
            result = list_directory(arguments.get("path", ""))
        elif tool_name == "read_file":
            result = read_file(arguments.get("file_path", ""))
        elif tool_name == "write_file":
            result = write_file(arguments.get("file_path", ""), arguments.get("content", ""))
        elif tool_name == "delete_file":
            result = delete_file(arguments.get("file_path", ""))
        elif tool_name == "copy_file":
            result = copy_file(arguments.get("source", ""), arguments.get("destination", ""))
        elif tool_name == "move_file":
            result = move_file(arguments.get("source", ""), arguments.get("destination", ""))
        elif tool_name == "search_files":
            result = search_files(arguments.get("pattern", ""), arguments.get("search_path", ""))
        elif tool_name == "get_file_info":
            result = get_file_info(arguments.get("file_path", ""))
        elif tool_name == "create_directory":
            result = create_directory(arguments.get("dir_path", ""))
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
