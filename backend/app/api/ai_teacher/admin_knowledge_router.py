"""Staff-managed catalog for the AI Teacher's offline knowledge answers."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_admin_panel_access, require_content_editor
from app.db.session import get_db
from app.models.user import User
from app.services.ai_teacher import knowledge_admin

router = APIRouter(prefix="/admin/ai-teacher/voice/knowledge", tags=["Admin - AI Teacher"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("")
def list_knowledge(db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    entries = knowledge_admin.list_entries(db)
    return {"entries": entries, "count": len(entries)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_knowledge(
    payload: knowledge_admin.KnowledgeEntryPayload,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_editor),
):
    return knowledge_admin.create_entry(db, payload, user, _ip(request))


@router.put("/{entry_id}")
def update_knowledge(
    entry_id: str,
    payload: knowledge_admin.KnowledgeEntryPayload,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_editor),
):
    return knowledge_admin.update_entry(db, entry_id, payload, user, _ip(request))


@router.delete("/{entry_id}")
def delete_knowledge(
    entry_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_editor),
):
    return knowledge_admin.delete_entry(db, entry_id, user, _ip(request))
