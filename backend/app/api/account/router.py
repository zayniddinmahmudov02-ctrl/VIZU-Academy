"""Account deletion requests (Google Play data-deletion requirement).

POST /account/deletion-request  public (no login): the web form of /delete-account; rate limited per IP, never reveals whether an account exists.
GET  /account/deletion-status   get_current_user: does the signed-in person already have a pending request (and does the confirmation need the password).
POST /account/deletion-request/me  get_current_user: the signed-in person asks for the deletion of their OWN account (password re-entered).
Nothing is deleted here; see app/services/account/deletion.py."""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.client_ip import client_ip
from app.db.session import get_db
from app.models.user import User
from app.services.account import deletion
from app.services.auth.rate_limit import RateLimited

router = APIRouter(prefix="/account", tags=["Account"])


class PublicDeletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    identifier: str = Field(min_length=3, max_length=255)
    message: str | None = Field(default=None, max_length=1000)


class OwnDeletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: bool = False
    password: str | None = Field(default=None, max_length=200)
    message: str | None = Field(default=None, max_length=1000)


@router.post("/deletion-request", status_code=202)
def public_deletion_request(body: PublicDeletionRequest, request: Request, db: Session = Depends(get_db)):
    try:
        deletion.request_from_web(db, body.identifier, body.message, client_ip(request))
    except RateLimited as exc:
        raise HTTPException(status_code=429, detail="RATE_LIMITED", headers={"Retry-After": str(exc.retry_after)}) from None
    except deletion.DeletionError as exc:
        raise HTTPException(status_code=422, detail=exc.code) from None
    return {"status": "received"}


@router.get("/deletion-status")
def deletion_status(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return deletion.status_for(db, current_user)


@router.post("/deletion-request/me", status_code=202)
def own_deletion_request(body: OwnDeletionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not body.confirm:
        raise HTTPException(status_code=422, detail="CONFIRM_REQUIRED")
    try:
        return deletion.request_from_account(db, current_user, body.password, body.message)
    except deletion.DeletionError as exc:
        raise HTTPException(status_code=403 if exc.code == "PASSWORD_INVALID" else 422, detail=exc.code) from None
