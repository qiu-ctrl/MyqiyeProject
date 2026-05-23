# 企业分析助手

基于 FastAPI + Vue 3 的企业数据分析系统，支持自然语言转 SQL 查询。

## 一键启动

```bash
# 复制环境配置
cp .env.example .env

# 编辑 .env 配置邮件和 AI API
# vim .env

# 启动所有服务
docker-compose up -d
```

访问：
- 前端：http://localhost:3000
- 后端 API：http://localhost:8000/docs

## 环境变量配置

```env
# 数据库
MYSQL_ROOT_PASSWORD=123456

# SMTP 邮件配置（用于发送验证码）
SMTP_HOST=smtp.qq.com
SMTP_PORT=587
SMTP_USER=your_email@qq.com
SMTP_PASSWORD=your授权码
SMTP_FROM=noreply@example.com

# AI API（可选）
QWEN_API_KEY=your_qwen_api_key
DASHSCOPE_API_KEY=your_dashscope_api_key
```

## 功能特性

- **邮箱注册/登录**：真实邮件验证码发送
- **游客模式**：30天有效期，无需注册
- **找回密码**：邮箱验证码重置
- **智能聊天**：类似 QWEN 的对话界面
- **Text2SQL**：自然语言查询数据库
- **Redis 缓存**：验证码和会话存储

## 技术栈

### 后端
- FastAPI + Uvicorn
- SQLAlchemy + PyMySQL
- Redis（验证码/会话）
- LangChain（AI 工具）

### 前端
- Vue 3 + Vite
- Pinia（状态管理）
- Vue Router

### 数据库
- MySQL 8.0（持久化）
- Redis 7（缓存）

## 项目结构

```
.
├── docker-compose.yml      # 一键部署配置
├── Dockerfile              # 部署入口
├── .env.example           # 环境变量模板
│
├── my-project-backend/    # 后端
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── routers/      # API 路由
│   │   ├── services/     # 业务服务
│   │   └── models/       # 数据模型
│   └── init_full.sql     # 数据库初始化
│
└── my-project-front/      # 前端
    ├── Dockerfile
    ├── package.json
    └── src/
        ├── views/         # 页面组件
        ├── stores/        # 状态管理
        ├── api/           # API 请求
        └── router/        # 路由配置
```

## 开发

```bash
# 前端开发
cd my-project-front
npm install
npm run dev

# 后端开发
cd my-project-backend
pip install -r requirements.txt
uvicorn app.routers.Fastapi:app --reload
```

## 测试账号

| 用户名 | 密码 | 类型 |
|--------|------|------|
| user001 | pwd_0001 | 管理员 |
| user002 | pwd_0002 | 普通用户 |

游客登录：直接点击"游客体验"按钮
