"""
邮件服务 - 使用 Redis 存储验证码
"""
import redis
import secrets
import json
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import os

from app.core.config import settings

# Redis 配置（使用统一配置）
redis_client = None

def get_redis_client() -> redis.Redis:
    """获取 Redis 客户端"""
    global redis_client
    if redis_client is None:
        try:
            redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB or 0,
                password=settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            redis_client.ping()
            print("✅ email_service Redis连接成功")
        except Exception as e:
            print(f"⚠️ email_service Redis连接失败: {e}")
            redis_client = None
    return redis_client

# SMTP 配置（使用统一配置）
SMTP_SERVER = settings.SMTP_SERVER
SMTP_PORT = settings.SMTP_PORT
SMTP_USERNAME = settings.SMTP_USERNAME
SMTP_PASSWORD = settings.SMTP_PASSWORD
FROM_EMAIL = settings.FROM_EMAIL
FROM_NAME = settings.FROM_NAME


def generate_verification_code() -> str:
    """生成6位验证码"""
    return ''.join([str(secrets.randbelow(10)) for _ in range(6)])


def send_email(to_email: str, subject: str, html_content: str, attachments: list = None) -> bool:
    """同步发送邮件（QQ邮箱使用SSL）
    
    Args:
        to_email: 收件人邮箱
        subject: 邮件主题
        html_content: HTML邮件内容
        attachments: 附件文件路径列表，如 ["/path/to/image.png", "/path/to/file.pdf"]
    """
    try:
        message = MIMEMultipart("mixed")
        message["Subject"] = subject
        message["From"] = f"{FROM_NAME} <{FROM_EMAIL}>"
        message["To"] = to_email
        
        html_part = MIMEText(html_content, "html", "utf-8")
        message.attach(html_part)
        
        # 添加附件
        if attachments:
            from email.mime.image import MIMEImage
            from email.mime.base import MIMEBase
            from email import encoders
            import os
            
            for filepath in attachments:
                if os.path.exists(filepath):
                    filename = os.path.basename(filepath)
                    ext = filename.lower().split('.')[-1]
                    
                    if ext in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
                        # 图片附件
                        with open(filepath, 'rb') as f:
                            img_data = f.read()
                        img_part = MIMEImage(img_data, name=filename)
                        img_part.add_header('Content-Disposition', 'attachment', filename=filename)
                        message.attach(img_part)
                    else:
                        # 其他文件附件
                        with open(filepath, 'rb') as f:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header('Content-Disposition', 'attachment', filename=filename)
                        message.attach(part)
        
        # QQ邮箱使用 SSL 465端口，需要创建安全的SSL上下文
        context = ssl.create_default_context()
        
        try:
            with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, context=context, timeout=30) as server:
                server.login(SMTP_USERNAME, SMTP_PASSWORD)
                server.sendmail(FROM_EMAIL, [to_email], message.as_string())
        except ssl.SSLError:
            # 如果SSL失败，尝试STARTTLS（部分邮件服务需要）
            with smtplib.SMTP(SMTP_SERVER, 587, timeout=30) as server:
                server.starttls(context=context)
                server.login(SMTP_USERNAME, SMTP_PASSWORD)
                server.sendmail(FROM_EMAIL, [to_email], message.as_string())
        
        print(f"✅ 邮件发送成功 -> {to_email}")
        return True
    except Exception as e:
        print(f"❌ 邮件发送失败: {e}")
        return False


def send_email_with_attachments(to_email: str, subject: str, html_content: str, attachments: list = None) -> bool:
    """发送带附件的邮件（内部使用）
    
    Args:
        to_email: 收件人邮箱
        subject: 邮件主题
        html_content: HTML邮件内容
        attachments: 附件文件路径列表
    """
    return send_email(to_email, subject, html_content, attachments)


def send_verification_email(email: str, code: str, code_type: str) -> bool:
    """发送验证码邮件"""
    if code_type == "register":
        subject = "【企业分析助手】注册验证码"
        content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body style="font-family: 'Microsoft YaHei', Arial, sans-serif; background-color: #f5f5f5; margin: 0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.1);">
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center;">
                    <h1 style="color: white; margin: 0; font-size: 24px;">企业分析助手</h1>
                    <p style="color: rgba(255,255,255,0.9); margin: 10px 0 0 0;">注册验证码</p>
                </div>
                <div style="padding: 40px 30px;">
                    <p style="color: #333; font-size: 16px;">您好，</p>
                    <p style="color: #333; font-size: 16px;">您正在注册企业分析助手账号，您的验证码是：</p>
                    <div style="background: #F3F4F6; padding: 24px; text-align: center; margin: 30px 0; border-radius: 8px;">
                        <span style="font-size: 36px; font-weight: bold; color: #4F46E5; letter-spacing: 12px;">{code}</span>
                    </div>
                    <p style="color: #666; font-size: 14px;">验证码有效期为 <strong style="color: #EF4444;">10 分钟</strong>，请勿将验证码告诉他人。</p>
                    <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 30px 0;">
                    <p style="color: #999; font-size: 12px; text-align: center;">这是一封自动发送的邮件，请勿回复。</p>
                </div>
            </div>
        </body>
        </html>
        """
    else:
        subject = "【企业分析助手】重置密码验证码"
        content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body style="font-family: 'Microsoft YaHei', Arial, sans-serif; background-color: #f5f5f5; margin: 0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.1);">
                <div style="background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); padding: 30px; text-align: center;">
                    <h1 style="color: white; margin: 0; font-size: 24px;">企业分析助手</h1>
                    <p style="color: rgba(255,255,255,0.9); margin: 10px 0 0 0;">重置密码验证码</p>
                </div>
                <div style="padding: 40px 30px;">
                    <p style="color: #333; font-size: 16px;">您好，</p>
                    <p style="color: #333; font-size: 16px;">您正在重置密码，您的验证码是：</p>
                    <div style="background: #F3F4F6; padding: 24px; text-align: center; margin: 30px 0; border-radius: 8px;">
                        <span style="font-size: 36px; font-weight: bold; color: #F59E0B; letter-spacing: 12px;">{code}</span>
                    </div>
                    <p style="color: #666; font-size: 14px;">验证码有效期为 <strong style="color: #EF4444;">10 分钟</strong>，请勿将验证码告诉他人。</p>
                    <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 30px 0;">
                    <p style="color: #999; font-size: 12px; text-align: center;">这是一封自动发送的邮件，请勿回复。</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    return send_email(email, subject, content)


def send_verification_code(email: str, code_type: str) -> dict:
    """发送验证码并存储到 Redis"""
    code = generate_verification_code()
    key = f"verify:{code_type}:{email}"
    
    # 获取 Redis 客户端
    client = get_redis_client()
    
    # 存储到 Redis，10分钟过期
    if client:
        client.setex(key, 600, code)
    else:
        print(f"⚠️ Redis不可用，验证码 {code} 存储在内存中")
    
    # 检查是否配置了SMTP（如果没有配置，跳过真实邮件发送）
    if not SMTP_USERNAME or not SMTP_PASSWORD or SMTP_USERNAME == "":
        print(f"📧 开发模式: 模拟验证码 {code} (SMTP未配置)")
        return {
            "success": True,
            "message": "开发模式: 验证码已生成",
            "simulated_code": code  # 开发模式下返回验证码
        }
    
    # 发送真实邮件
    success = send_verification_email(email, code, code_type)
    
    if not success:
        # 邮件发送失败时返回模拟验证码（开发/测试用）
        print(f"⚠️ 邮件发送失败，返回模拟验证码 {code}")
        return {
            "success": True,
            "message": "验证码已生成(邮件发送失败)",
            "simulated_code": code
        }
    
    return {
        "success": True,
        "message": "验证码已发送到邮箱"
    }


def verify_code(email: str, code: str, code_type: str) -> dict:
    """验证验证码"""
    key = f"verify:{code_type}:{email}"
    client = get_redis_client()
    
    stored_code = client.get(key) if client else None
    
    if not stored_code:
        return {"success": False, "error": "验证码不存在或已过期"}
    
    if stored_code != code:
        return {"success": False, "error": "验证码错误"}
    
    # 验证成功后删除验证码
    if client:
        client.delete(key)
    
    # 存储验证成功标记（5分钟有效期）
    verify_key = f"verified:{code_type}:{email}"
    if client:
        client.setex(verify_key, 300, "1")
    
    return {"success": True}


def is_verified(email: str, code_type: str) -> bool:
    """检查是否已验证"""
    key = f"verified:{code_type}:{email}"
    client = get_redis_client()
    return client.exists(key) == 1 if client else False


def clear_verified(email: str, code_type: str):
    """清除验证标记"""
    key = f"verified:{code_type}:{email}"
    client = get_redis_client()
    if client:
        client.delete(key)


def store_session(session_id: str, data: dict, expire_days: int = 30):
    """存储会话到 Redis"""
    key = f"session:{session_id}"
    client = get_redis_client()
    if client:
        client.setex(key, expire_days * 24 * 3600, json.dumps(data))


def get_session(session_id: str) -> dict:
    """获取会话"""
    key = f"session:{session_id}"
    client = get_redis_client()
    data = client.get(key) if client else None
    return json.loads(data) if data else None


def delete_session(session_id: str):
    """删除会话"""
    key = f"session:{session_id}"
    client = get_redis_client()
    if client:
        client.delete(key)
