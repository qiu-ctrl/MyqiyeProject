"""
对话管理路由
"""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import List, Optional

from app.models.main_DB import get_session
from app.routers.auth_routes import get_current_user

router = APIRouter(prefix="/chats", tags=["对话管理"])


class ChatCreate(BaseModel):
    title: Optional[str] = None


class ChatUpdate(BaseModel):
    title: Optional[str] = None


class ChatResponse(BaseModel):
    id: int
    user_id: int
    title: Optional[str]
    thread_id: str
    create_time: Optional[str]
    update_time: Optional[str]


@router.get("", response_model=List[ChatResponse])
def list_chats(session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """获取用户的所有对话"""
    result = session.execute(text(
        "SELECT id, user_id, title, thread_id, create_time, update_time FROM t_chat WHERE user_id = :user_id ORDER BY update_time DESC"
    ), {"user_id": user["id"]})
    rows = result.fetchall()
    return [
        {
            "id": r[0],
            "user_id": r[1],
            "title": r[2],
            "thread_id": r[3],
            "create_time": str(r[4]) if r[4] else None,
            "update_time": str(r[5]) if r[5] else None
        }
        for r in rows
    ]


@router.post("", response_model=dict)
def create_chat(chat_data: ChatCreate, session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """创建新对话"""
    thread_id = str(uuid.uuid4())
    title = chat_data.title or f"新对话"
    
    session.execute(text(
        "INSERT INTO t_chat (user_id, title, thread_id) VALUES (:user_id, :title, :thread_id)"
    ), {"user_id": user["id"], "title": title, "thread_id": thread_id})
    session.commit()
    
    result = session.execute(text("SELECT LAST_INSERT_ID()"))
    chat_id = result.scalar()
    
    return {"id": chat_id, "title": title, "thread_id": thread_id}


@router.get("/{chat_id}", response_model=ChatResponse)
def get_chat(chat_id: int, session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """获取单个对话"""
    result = session.execute(text(
        "SELECT id, user_id, title, thread_id, create_time, update_time FROM t_chat WHERE id = :id AND user_id = :user_id"
    ), {"id": chat_id, "user_id": user["id"]})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    return {
        "id": row[0],
        "user_id": row[1],
        "title": row[2],
        "thread_id": row[3],
        "create_time": str(row[4]) if row[4] else None,
        "update_time": str(row[5]) if row[5] else None
    }


@router.put("/{chat_id}", response_model=dict)
def update_chat(chat_id: int, chat_data: ChatUpdate, session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """更新对话标题"""
    if chat_data.title is not None:
        session.execute(text(
            "UPDATE t_chat SET title = :title WHERE id = :id AND user_id = :user_id"
        ), {"title": chat_data.title, "id": chat_id, "user_id": user["id"]})
        session.commit()
    return {"message": "更新成功"}


@router.delete("/{chat_id}", response_model=dict)
def delete_chat(chat_id: int, session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """删除对话"""
    # 获取 thread_id 用于清除记忆
    result = session.execute(text(
        "SELECT thread_id FROM t_chat WHERE id = :id AND user_id = :user_id"
    ), {"id": chat_id, "user_id": user["id"]})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    thread_id = row[0]
    
    # 删除数据库记录
    session.execute(text("DELETE FROM t_chat WHERE id = :id AND user_id = :user_id"), 
                   {"id": chat_id, "user_id": user["id"]})
    session.commit()
    
    # 清除 Redis 记忆
    from app.services.agent.redis_memory import get_conversation_memory
    memory = get_conversation_memory()
    memory.clear_history(thread_id)
    
    return {"message": "删除成功"}
