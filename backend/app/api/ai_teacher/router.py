"""AI Teacher API (students). Every route needs a login (`get_current_user`) and only touches the caller's own usage and conversation; the rules
(50 / day in Asia/Tashkent, German-only scope, rate limit) live in app/services/ai_teacher/service.py."""

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.ai_teacher import service

router = APIRouter(prefix="/ai-teacher", tags=["AI Teacher"])


class ChatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=service.MAX_MESSAGE * 2)
    level: str = Field(default="A1", max_length=2)


@router.get("/usage")
def get_usage(response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "private, no-store"
    return service.usage(db, user)


@router.post("/chat")
def post_chat(payload: ChatIn, response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "private, no-store"
    return service.chat(db, user, payload.message, payload.level)


@router.get("/history")
def get_history(response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "private, no-store"
    return {"items": service.history(db, user)}


@router.delete("/history")
def delete_history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {"deleted": service.clear_history(db, user)}
