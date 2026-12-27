"""Daily study reminders. Every endpoint needs a signed-in user and only ever touches that user's own rows."""

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.reminders import service

router = APIRouter(prefix="/reminders", tags=["Reminders"])


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Kinds(_Body):
    kurs: bool | None = None
    wortschatz: bool | None = None
    media: bool | None = None


class SettingsBody(_Body):
    enabled: bool | None = None
    timezone: str | None = Field(default=None, max_length=64)
    kinds: Kinds | None = None
    times: dict[str, str] | None = Field(default=None, max_length=10)


class SubscriptionBody(_Body):
    endpoint: str = Field(min_length=10, max_length=2000)
    p256dh: str = Field(min_length=10, max_length=200)
    auth: str = Field(min_length=10, max_length=64)
    user_action: bool = False
    timezone: str | None = Field(default=None, max_length=64)


class EndpointBody(_Body):
    endpoint: str = Field(min_length=10, max_length=2000)


class TestBody(_Body):
    endpoint: str | None = Field(default=None, max_length=2000)


class AppSyncBody(_Body):
    permission: bool


@router.get("")
def get_reminders(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return service.present(db, current_user.id)


@router.put("/settings")
def put_settings(body: SettingsBody, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    kinds = body.kinds.model_dump(exclude_none=True) if body.kinds else None
    return service.update_settings(db, current_user.id, enabled=body.enabled, tz=body.timezone, kinds=kinds, times=body.times)


@router.post("/subscriptions")
def post_subscription(body: SubscriptionBody, request: Request, db: Session = Depends(get_db),
                      current_user: User = Depends(get_current_user)):
    return service.save_subscription(db, current_user.id, endpoint=body.endpoint, p256dh=body.p256dh, auth=body.auth,
                                     user_agent=request.headers.get("user-agent", ""), user_action=body.user_action, tz=body.timezone)


@router.delete("/subscriptions", status_code=204)
def delete_subscription(body: EndpointBody, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service.delete_subscription(db, current_user.id, body.endpoint)


@router.post("/test")
def send_test(body: TestBody, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return service.send_test(db, current_user.id, body.endpoint)


@router.post("/app-sync")
def app_sync(body: AppSyncBody, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return service.app_sync(db, current_user.id, permission=body.permission)


@router.get("/resume")
def resume(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return {"path": service.resume_path(db, current_user.id)}
