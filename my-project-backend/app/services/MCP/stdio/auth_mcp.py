#!/usr/bin/env python3
"""
Auth MCP 工具 - 邮箱认证相关
"""
import sys
import json
import re
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional

# 简化的内存存储（生产环境应使用数据库）
verification_codes = {}  # email -> {code, expire, type}
user_sessions = {}  # session_id -> user_data


def generate_verification_code():
    """生成6位验证码"""
    return ''.join([str(secrets.randbelow(10)) for _ in range(6)])


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """SHA256密码哈希"""
    if salt is None:
        salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${hashed}"


def verify_password(plain: str, hashed: str) -> bool:
    """验证密码"""
    try:
        salt, stored = hashed.split('$')
        computed = hashlib.sha256((salt + plain).encode()).hexdigest()
        return computed == stored
    except:
        return False


def send_verification_code(email: str, code_type: str) -> dict:
    """
    发送验证码
    code_type: 'register' | 'reset'
    """
    # 验证邮箱格式
    if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
        return {"success": False, "error": "邮箱格式不正确"}
    
    # 生成验证码
    code = generate_verification_code()
    expire = datetime.now() + timedelta(minutes=10)
    
    verification_codes[email] = {
        "code": code,
        "expire": expire,
        "type": code_type
    }
    
    # TODO: 实际发送邮件
    # 这里打印到日志，生产环境应该调用SMTP发送真实邮件
    print(f"[邮件发送模拟] 发送到 {email}, 验证码: {code}, 类型: {code_type}", flush=True)
    
    return {
        "success": True,
        "message": f"验证码已发送到 {email}",
        "simulated_code": code  # 开发模式下返回验证码方便测试
    }


def verify_code(email: str, code: str, code_type: str) -> dict:
    """验证验证码"""
    if email not in verification_codes:
        return {"success": False, "error": "验证码不存在或已过期"}
    
    stored = verification_codes[email]
    
    if stored["code"] != code:
        return {"success": False, "error": "验证码错误"}
    
    if datetime.now() > stored["expire"]:
        del verification_codes[email]
        return {"success": False, "error": "验证码已过期"}
    
    if stored["type"] != code_type:
        return {"success": False, "error": "验证码类型不匹配"}
    
    return {"success": True}


def register_user(email: str, username: str, password: str, code: str) -> dict:
    """用户注册"""
    # 验证验证码
    verify_result = verify_code(email, code, "register")
    if not verify_result["success"]:
        return verify_result
    
    # TODO: 将用户信息写入数据库
    # 这里简化为返回成功
    del verification_codes[email]  # 清除已使用的验证码
    
    return {
        "success": True,
        "message": "注册成功",
        "user": {
            "email": email,
            "username": username
        }
    }


def reset_password(email: str, code: str, new_password: str) -> dict:
    """重置密码"""
    # 验证验证码
    verify_result = verify_code(email, code, "reset")
    if not verify_result["success"]:
        return verify_result
    
    # TODO: 更新数据库中的密码
    del verification_codes[email]
    
    return {
        "success": True,
        "message": "密码重置成功"
    }


def create_guest_session() -> dict:
    """创建游客会话"""
    session_id = secrets.token_urlsafe(32)
    expire = datetime.now() + timedelta(days=30)  # 30天有效期
    
    user_sessions[session_id] = {
        "type": "guest",
        "created": datetime.now(),
        "expire": expire,
        "username": f"游客_{secrets.token_hex(4)}"
    }
    
    return {
        "success": True,
        "session_id": session_id,
        "expire": expire.isoformat(),
        "username": user_sessions[session_id]["username"]
    }


def handle_request(method: str, params: dict) -> dict:
    """处理请求"""
    if method == "send_verification_code":
        return send_verification_code(params.get("email", ""), params.get("type", "register"))
    elif method == "verify_code":
        return verify_code(params.get("email", ""), params.get("code", ""), params.get("type", "register"))
    elif method == "register":
        return register_user(
            params.get("email", ""),
            params.get("username", ""),
            params.get("password", ""),
            params.get("code", "")
        )
    elif method == "reset_password":
        return reset_password(
            params.get("email", ""),
            params.get("code", ""),
            params.get("new_password", "")
        )
    elif method == "guest_login":
        return create_guest_session()
    else:
        return {"success": False, "error": f"Unknown method: {method}"}


if __name__ == "__main__":
    import sys
    
    # 从stdin读取请求
    request = json.loads(sys.stdin.read())
    result = handle_request(request.get("method", ""), request.get("params", {}))
    print(json.dumps(result))
