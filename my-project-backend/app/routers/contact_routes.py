"""
通讯录路由
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import List, Optional

from app.models.main_DB import get_session
from app.routers.auth_routes import get_current_user

router = APIRouter(prefix="/contacts", tags=["通讯录"])


class ContactCreate(BaseModel):
    email: str
    name: Optional[str] = None
    remark: Optional[str] = None


class ContactUpdate(BaseModel):
    email: Optional[str] = None
    name: Optional[str] = None
    remark: Optional[str] = None


class ContactResponse(BaseModel):
    id: int
    email: str
    name: Optional[str]
    remark: Optional[str]
    create_time: Optional[str]


@router.get("", response_model=List[ContactResponse])
def list_contacts(session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """获取通讯录列表"""
    result = session.execute(text("SELECT id, email, name, remark, create_time FROM t_contact ORDER BY id"))
    rows = result.fetchall()
    return [
        {
            "id": r[0],
            "email": r[1],
            "name": r[2],
            "remark": r[3],
            "create_time": str(r[4]) if r[4] else None
        }
        for r in rows
    ]


@router.post("", response_model=dict)
def create_contact(contact: ContactCreate, session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """创建联系人"""
    session.execute(text(
        "INSERT INTO t_contact (email, name, remark) VALUES (:email, :name, :remark)"
    ), {"email": contact.email, "name": contact.name, "remark": contact.remark})
    session.commit()
    return {"message": "创建成功"}


@router.put("/{contact_id}", response_model=dict)
def update_contact(contact_id: int, contact: ContactUpdate, session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """更新联系人"""
    updates = []
    params = {"id": contact_id}
    if contact.email is not None:
        updates.append("email = :email")
        params["email"] = contact.email
    if contact.name is not None:
        updates.append("name = :name")
        params["name"] = contact.name
    if contact.remark is not None:
        updates.append("remark = :remark")
        params["remark"] = contact.remark
    
    if updates:
        session.execute(text(f"UPDATE t_contact SET {', '.join(updates)} WHERE id = :id"), params)
        session.commit()
    return {"message": "更新成功"}


@router.delete("/{contact_id}", response_model=dict)
def delete_contact(contact_id: int, session: Session = Depends(get_session), user: dict = Depends(get_current_user)):
    """删除联系人"""
    session.execute(text("DELETE FROM t_contact WHERE id = :id"), {"id": contact_id})
    session.commit()
    return {"message": "删除成功"}
