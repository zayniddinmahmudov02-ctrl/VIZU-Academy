"""Admin panel -> Analytics -> Public Statistics (rules in app/services/about_statistics.py). Staff may read the exact definitions and the last
snapshot (`require_admin_panel_access`); changing the activity period / optional switches and refreshing the cache is SUPER_ADMIN only
(`require_super_admin`) and audited. There is no endpoint that sets a number."""

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.dependencies.auth import require_admin_panel_access, require_super_admin
from app.db.session import get_db
from app.models.user import User
from app.services import about_statistics

router = APIRouter(prefix="/admin/public-statistics", tags=["Admin public statistics"])


class SettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activity_period_days: int | None = Field(default=None, ge=about_statistics.MIN_PERIOD_DAYS, le=about_statistics.MAX_PERIOD_DAYS)
    optional: dict[str, bool] | None = None


@router.get("")
def overview(response: Response, db: Session = Depends(get_db), _: User = Depends(require_admin_panel_access)):
    response.headers["Cache-Control"] = "no-store"
    return about_statistics.admin_payload(db)


@router.put("/settings")
def update_settings(body: SettingsUpdate, db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    about_statistics.update_settings(db, admin, body.activity_period_days, body.optional)
    return about_statistics.admin_payload(db)


@router.post("/refresh")
def refresh(db: Session = Depends(get_db), admin: User = Depends(require_super_admin)):
    about_statistics.refresh(db, admin)
    return about_statistics.admin_payload(db)
