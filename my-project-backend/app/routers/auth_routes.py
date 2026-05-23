"""
登录认证和权限管理路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import text
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime, timedelta
import hashlib
import jwt
import re
import logging
from typing import Optional

from app.models.main_DB import get_session

logger = logging.getLogger(__name__)

router = APIRouter(prefix='/auth', tags=['登录认证'])

# JWT 配置
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
    """简单密码哈希 - 使用SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证明文密码是否匹配哈希密码"""
    try:
        if "$" in hashed_password:
            # 新格式: salt$hash
            parts = hashed_password.split("$")
            if len(parts) >= 2:
                salt = parts[0]
                stored_hash = "$".join(parts[1:])
                computed = hashlib.sha256((salt + plain_password).encode('utf-8')).hexdigest()
                return computed == stored_hash
        # 旧格式: 直接SHA256
        return hash_password(plain_password) == hashed_password
    except Exception:
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建 JWT token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=30))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


class Token(BaseModel):
    access_token: str
    token_type: str


class UserInfo(BaseModel):
    id: int
    username: str
    is_admin: bool


class LoginRequest(BaseModel):
    username: str
    password: str


def is_email(value: str) -> bool:
    """判断是否为邮箱格式"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, value))


# 获取当前用户
def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="无效的认证")
        user_id = int(user_id)
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(status_code=401, detail="无效的认证")
    
    result = session.execute(text("SELECT id, username, is_admin, is_active FROM t_user WHERE id = :id"), {"id": user_id})
    user = result.fetchone()
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    
    # 检查用户是否激活
    if not user[3]:  # is_active
        raise HTTPException(status_code=403, detail="用户已被禁用")
    
    return {"id": user[0], "username": user[1], "is_admin": bool(user[2])}


@router.post("/login", response_model=Token)
def login(request: LoginRequest, session: Session = Depends(get_session)):
    """登录接口 - 支持用户名或邮箱登录"""
    logger.info(f"登录尝试: {request.username}")
    
    try:
        # 判断是邮箱登录还是用户名登录
        if is_email(request.username):
            # 邮箱登录 - 按邮箱查找用户
            result = session.execute(text(
                "SELECT id, username, password, is_admin, is_active FROM t_user WHERE email = :email"
            ), {"email": request.username})
        else:
            # 用户名登录
            result = session.execute(text(
                "SELECT id, username, password, is_admin, is_active FROM t_user WHERE username = :username"
            ), {"username": request.username})
        
        user = result.fetchone()
        
        if not user:
            logger.warning(f"用户不存在: {request.username}")
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        
        logger.info(f"用户找到: {user[1]}, is_active={user[4]}")
        
        # 检查用户是否激活
        if not user[4]:  # is_active
            logger.warning(f"用户被禁用: {request.username}")
            raise HTTPException(status_code=403, detail="用户已被禁用")
        
        # 验证密码
        if not verify_password(request.password, user[2]):  # password
            logger.warning(f"密码错误: {request.username}")
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        
        access_token = create_access_token(data={"sub": str(user[0])})
        logger.info(f"登录成功: {user[1]}")
        
        return {"access_token": access_token, "token_type": "bearer"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"登录异常: {str(e)}")
        raise HTTPException(status_code=500, detail="服务器内部错误")


@router.get("/me", response_model=UserInfo)
def get_me(current_user: dict = Depends(get_current_user)):
    """获取当前用户信息"""
    return UserInfo(
        id=current_user["id"],
        username=current_user["username"],
        is_admin=current_user["is_admin"]
    )


@router.post("/logout")
def logout(current_user: dict = Depends(get_current_user)):
    """登出接口（前端删除 token 即可）"""
    return {"message": "已登出"}


import hashlib
import secrets
import redis
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import os

# Redis 配置
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD") or None

# SMTP 配置
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.qq.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", "")
FROM_NAME = os.getenv("FROM_NAME", "企业分析助手")


def get_redis_client():
    """获取 Redis 客户端"""
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, password=REDIS_PASSWORD, decode_responses=True)


def send_email(to_email: str, subject: str, html_content: str) -> bool:
    """发送邮件"""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{FROM_NAME} <{FROM_EMAIL}>"
        msg['To'] = to_email
        
        html_part = MIMEText(html_content, 'html', 'utf-8')
        msg.attach(html_part)
        
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.sendmail(FROM_EMAIL, [to_email], msg.as_string())
        
        logger.info(f"邮件发送成功: {to_email}")
        return True
    except Exception as e:
        logger.error(f"邮件发送失败: {str(e)}")
        return False


class SendCodeRequest(BaseModel):
    email: str
    type: str = "register"


@router.post("/send-code")
def send_verification_code(request: SendCodeRequest):
    """发送验证码接口"""
    # 验证邮箱格式
    if not is_email(request.email):
        raise HTTPException(status_code=400, detail="邮箱格式不正确")
    
    # 检查是否频繁发送
    try:
        r = get_redis_client()
        last_send_key = f"email_code:last_send:{request.email}"
        last_send = r.get(last_send_key)
        if last_send:
            raise HTTPException(status_code=429, detail="发送太频繁，请稍后再试")
    except:
        pass  # Redis 不可用时跳过检查
    
    # 生成6位验证码
    code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
    
    # 存储验证码到 Redis（10分钟有效期）
    try:
        r = get_redis_client()
        code_key = f"email_code:{request.email}:{request.type}"
        r.setex(code_key, 600, code)  # 10分钟有效期
        r.setex(last_send_key, 60, "1")  # 60秒内不能重复发送
    except Exception as e:
        logger.warning(f"Redis 存储验证码失败: {e}")
    
    # 发送邮件
    if request.type == "register":
        subject = "【企业分析助手】注册验证码"
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0;">企业分析助手</h1>
            </div>
            <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px;">
                <h2 style="color: #333;">您好！</h2>
                <p style="color: #666; font-size: 16px;">您正在注册企业分析助手账号，您的验证码是：</p>
                <div style="background: white; padding: 20px; text-align: center; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                    <span style="font-size: 32px; font-weight: bold; color: #667eea; letter-spacing: 8px;">{code}</span>
                </div>
                <p style="color: #999; font-size: 14px;">验证码有效期为10分钟，请勿告诉他人。</p>
            </div>
        </body>
        </html>
        """
    else:
        subject = "【企业分析助手】重置密码验证码"
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0;">企业分析助手</h1>
            </div>
            <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px;">
                <h2 style="color: #333;">您好！</h2>
                <p style="color: #666; font-size: 16px;">您正在重置密码，您的验证码是：</p>
                <div style="background: white; padding: 20px; text-align: center; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                    <span style="font-size: 32px; font-weight: bold; color: #667eea; letter-spacing: 8px;">{code}</span>
                </div>
                <p style="color: #999; font-size: 14px;">验证码有效期为10分钟，请勿告诉他人。</p>
            </div>
        </body>
        </html>
        """
    
    success = send_email(request.email, subject, html_content)
    
    if not success:
        raise HTTPException(status_code=500, detail="邮件发送失败，请检查邮箱地址")
    
    return {
        "success": True,
        "message": f"验证码已发送到 {request.email}"
    }


class RegisterRequest(BaseModel):
    email: str
    username: str
    password: str
    code: str


@router.post("/register")
def register(request: RegisterRequest, session: Session = Depends(get_session)):
    """用户注册接口"""
    # 验证邮箱格式
    if not is_email(request.email):
        raise HTTPException(status_code=400, detail="邮箱格式不正确")
    
    # 验证用户名
    if len(request.username) < 2 or len(request.username) > 20:
        raise HTTPException(status_code=400, detail="用户名长度需在2-20个字符之间")
    
    # 验证密码
    if len(request.password) < 6:
        raise HTTPException(status_code=400, detail="密码长度至少6位")
    
    # 检查邮箱是否已注册
    result = session.execute(text("SELECT id FROM t_user WHERE email = :email"), {"email": request.email})
    if result.fetchone():
        raise HTTPException(status_code=400, detail="该邮箱已注册")
    
    # 检查用户名是否已存在
    result = session.execute(text("SELECT id FROM t_user WHERE username = :username"), {"username": request.username})
    if result.fetchone():
        raise HTTPException(status_code=400, detail="用户名已被使用")
    
    # 验证验证码
    try:
        r = get_redis_client()
        code_key = f"email_code:{request.email}:register"
        stored_code = r.get(code_key)
        
        if not stored_code:
            raise HTTPException(status_code=400, detail="验证码已过期，请重新发送")
        
        if stored_code != request.code:
            raise HTTPException(status_code=400, detail="验证码错误")
        
        # 验证成功后删除验证码
        r.delete(code_key)
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Redis 验证失败: {e}")
        raise HTTPException(status_code=400, detail="验证码验证服务异常")
    
    # 创建用户
    password_hash = hashlib.sha256(request.password.encode()).hexdigest()
    now = datetime.now()
    
    session.execute(text("""
        INSERT INTO t_user (username, password, email, is_admin, is_active, create_time, update_time)
        VALUES (:username, :password, :email, 0, 1, :create_time, :update_time)
    """), {
        "username": request.username,
        "password": password_hash,
        "email": request.email,
        "create_time": now,
        "update_time": now
    })
    session.commit()
    
    logger.info(f"注册成功: {request.username}")
    
    return {"success": True, "message": "注册成功，请登录"}


# ==================== 管理员 CRUD 路由 ====================

class DeptCreate(BaseModel):
    dname: str
    city: str = "未知城市"
    pid: Optional[int] = None
    leader_id: Optional[int] = None


class DeptUpdate(BaseModel):
    dname: Optional[str] = None
    city: Optional[str] = None
    leader_id: Optional[int] = None


class EmpCreate(BaseModel):
    emp_name: str
    sal: Optional[float] = None
    bonus: Optional[int] = 0
    gender: str
    dept_id: int
    is_manager: bool = False


class EmpUpdate(BaseModel):
    emp_name: Optional[str] = None
    sal: Optional[float] = None
    bonus: Optional[int] = None
    is_leave: Optional[bool] = None
    gender: Optional[str] = None
    dept_id: Optional[int] = None
    is_manager: Optional[bool] = None


def require_admin(current_user: dict = Depends(get_current_user)):
    """权限检查：只有管理员可执行"""
    if not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user


# 部门管理
@router.post("/depts", response_model=dict)
def create_dept(dept: DeptCreate, session: Session = Depends(get_session), user: dict = Depends(require_admin)):
    """创建部门（仅管理员）"""
    session.execute(text("""
        INSERT INTO t_dept (dname, city, pid, leader_id) VALUES (:dname, :city, :pid, :leader_id)
    """), {"dname": dept.dname, "city": dept.city, "pid": dept.pid, "leader_id": dept.leader_id})
    session.commit()
    return {"message": "部门创建成功"}


@router.put("/depts/{dept_id}", response_model=dict)
def update_dept(dept_id: int, dept: DeptUpdate, session: Session = Depends(get_session), user: dict = Depends(require_admin)):
    """更新部门（仅管理员）"""
    updates = []
    params = {"id": dept_id}
    if dept.dname is not None:
        updates.append("dname = :dname")
        params["dname"] = dept.dname
    if dept.city is not None:
        updates.append("city = :city")
        params["city"] = dept.city
    if dept.leader_id is not None:
        updates.append("leader_id = :leader_id")
        params["leader_id"] = dept.leader_id
    
    if updates:
        sql = f"UPDATE t_dept SET {', '.join(updates)} WHERE id = :id"
        session.execute(text(sql), params)
        session.commit()
    return {"message": "部门更新成功"}


@router.delete("/depts/{dept_id}", response_model=dict)
def delete_dept(dept_id: int, session: Session = Depends(get_session), user: dict = Depends(require_admin)):
    """删除部门（仅管理员）"""
    session.execute(text("DELETE FROM t_dept WHERE id = :id"), {"id": dept_id})
    session.commit()
    return {"message": "部门删除成功"}


# 员工管理
@router.post("/emps", response_model=dict)
def create_emp(emp: EmpCreate, session: Session = Depends(get_session), user: dict = Depends(require_admin)):
    """创建员工（仅管理员）"""
    session.execute(text("""
        INSERT INTO t_emp (emp_name, sal, bonus, gender, dept_id, is_manager)
        VALUES (:emp_name, :sal, :bonus, :gender, :dept_id, :is_manager)
    """), {"emp_name": emp.emp_name, "sal": emp.sal, "bonus": emp.bonus, 
           "gender": emp.gender, "dept_id": emp.dept_id, "is_manager": emp.is_manager})
    session.commit()
    return {"message": "员工创建成功"}


@router.put("/emps/{emp_id}", response_model=dict)
def update_emp(emp_id: int, emp: EmpUpdate, session: Session = Depends(get_session), user: dict = Depends(require_admin)):
    """更新员工（仅管理员）"""
    updates = []
    params = {"id": emp_id}
    
    if emp.emp_name is not None:
        updates.append("emp_name = :emp_name")
        params["emp_name"] = emp.emp_name
    if emp.sal is not None:
        updates.append("sal = :sal")
        params["sal"] = emp.sal
    if emp.bonus is not None:
        updates.append("bonus = :bonus")
        params["bonus"] = emp.bonus
    if emp.is_leave is not None:
        updates.append("is_leave = :is_leave")
        params["is_leave"] = emp.is_leave
    if emp.gender is not None:
        updates.append("gender = :gender")
        params["gender"] = emp.gender
    if emp.dept_id is not None:
        updates.append("dept_id = :dept_id")
        params["dept_id"] = emp.dept_id
    if emp.is_manager is not None:
        updates.append("is_manager = :is_manager")
        params["is_manager"] = emp.is_manager
    
    if updates:
        sql = f"UPDATE t_emp SET {', '.join(updates)} WHERE id = :id"
        session.execute(text(sql), params)
        session.commit()
    return {"message": "员工更新成功"}


@router.delete("/emps/{emp_id}", response_model=dict)
def delete_emp(emp_id: int, session: Session = Depends(get_session), user: dict = Depends(require_admin)):
    """删除员工（仅管理员）"""
    session.execute(text("DELETE FROM t_emp WHERE id = :id"), {"id": emp_id})
    session.commit()
    return {"message": "员工删除成功"}
