from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware

from app.routers.text2sql_router.text2sql import text2
from app.routers.auth_routes import router as auth_router
from app.routers.agent_routers.agent_router import router as agent_router
from app.routers.contact_routes import router as contact_router
from app.routers.chat_routes import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动时初始化数据库"""
    from app.models.init_data import init_db_data
    try:
        init_db_data()
    except Exception as e:
        print(f"数据库初始化失败: {e}")
    yield


app = FastAPI(lifespan=lifespan)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return 'hello'

@app.get("/health")
def health_check():
    """健康检查接口 - 用于排查问题"""
    from app.models.main_DB import engine
    from sqlalchemy import text
    
    result = {
        "status": "ok",
        "database": "unknown",
        "redis": "unknown"
    }
    
    # 检查数据库连接
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            result["database"] = "connected"
    except Exception as e:
        result["database"] = f"error: {str(e)}"
        result["status"] = "degraded"
    
    # 检查 Redis 连接
    try:
        import os
        redis_host = os.getenv("REDIS_HOST", "redis")
        redis_port = int(os.getenv("REDIS_PORT", "6379"))
        import redis
        r = redis.Redis(host=redis_host, port=redis_port, db=0)
        r.ping()
        result["redis"] = "connected"
    except Exception as e:
        result["redis"] = f"error: {str(e)}"
        result["status"] = "degraded"
    
    return result

@app.get("/text_to_sql/{name}")
def say_hello(name: str):
    return {"message": f"Hello {name}"}

app.include_router(text2)
app.include_router(auth_router)
app.include_router(agent_router)
app.include_router(contact_router)
app.include_router(chat_router)

if __name__ == "__main__":

    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
