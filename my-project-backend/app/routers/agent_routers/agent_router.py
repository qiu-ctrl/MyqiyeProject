"""
Agent 路由 - 提供 Agent 对话接口
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, AsyncIterator
import asyncio

from app.services.agent.main_agent import get_agent_service, format_debug_output
from app.routers.auth_routes import get_current_user

router = APIRouter(prefix='/agent', tags=['Agent 智能助手'])


class ChatRequest(BaseModel):
    """聊天请求"""
    question: Optional[str] = None
    message: Optional[str] = None
    thread_id: Optional[str] = "default"
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "question": "薪资最高的员工是谁",
                "thread_id": "default"
            }
        }
    }
    
    def get_question(self) -> str:
        """获取问题文本"""
        return self.question or self.message or ""


class ChatResponse(BaseModel):
    """聊天响应"""
    answer: str
    thread_id: str


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Agent 聊天接口
    
    - 用户发送消息
    - Agent 使用 Text2SQL 和 PythonREPL 工具回答
    - 支持多轮对话（通过 thread_id 关联）
    """
    try:
        print(f"\n{'='*60}")
        print(f"👤 用户: {current_user['username']}")
        print(f"📝 消息: {request.get_question()}")
        print(f"🧵 Thread: {request.thread_id}")
        print(f"{'='*60}\n")
        
        agent_service = await get_agent_service()
        
        # 调用 Agent
        response = await agent_service.chat(
            message=request.get_question(),
            thread_id=request.thread_id
        )
        
        print(f"\n{'='*60}")
        print(f"🤖 Agent 回复: {response.message}")
        print(f"🔧 工具调用: {len(response.tool_calls)} 次")
        print(f"{'='*60}\n")
        
        return ChatResponse(answer=response.message, thread_id=request.thread_id)
        
    except Exception as e:
        print(f"❌ Agent 错误: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Agent 流式聊天接口
    
    - 用户发送消息
    - Agent 流式返回响应
    - 支持多轮对话
    """
    async def generate():
        try:
            agent_service = await get_agent_service()
            
            async for chunk in agent_service.stream_chat(
                message=request.get_question(),
                thread_id=request.thread_id
            ):
                yield f"data: {json.dumps({'content': chunk})}\n\n"
            
            yield f"data: {json.dumps({'done': True})}\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@router.get("/history/{thread_id}")
async def get_history(
    thread_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取对话历史
    """
    try:
        agent_service = await get_agent_service()
        
        # 使用 LangGraph Memory 获取历史
        history = await agent_service.get_history(thread_id)
        return {
            "thread_id": thread_id,
            "messages": history
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/history/{thread_id}")
async def clear_history(
    thread_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    清除对话历史
    """
    if not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="需要管理员权限")
    
    try:
        agent_service = await get_agent_service()
        await agent_service.clear_history(thread_id)
        return {"message": "历史已清除"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/image/{filename}")
async def get_chart_image(
    filename: str,
    current_user: dict = Depends(get_current_user)
):
    """
    获取 Agent 生成的图表图片
    """
    from fastapi.responses import FileResponse
    import os
    
    # 安全检查：只允许访问 /tmp 目录下的文件
    if ".." in filename or filename.startswith("/"):
        raise HTTPException(status_code=403, detail="无效的文件路径")
    
    file_path = f"/tmp/{filename}"
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(
        file_path,
        media_type="image/png",
        filename=filename
    )


@router.get("/status")
async def get_status(current_user: dict = Depends(get_current_user)):
    """
    获取 Agent 状态
    """
    try:
        agent_service = await get_agent_service()
        
        return {
            "initialized": agent_service._initialized,
            "redis_connected": agent_service.memory is not None,
            "status": "ready" if agent_service._initialized else "initializing"
        }
        
    except Exception as e:
        return {
            "initialized": False,
            "error": str(e),
            "status": "error"
        }
