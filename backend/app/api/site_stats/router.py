"""Site statistics panel ("Abonnenten" / "Jetzt online") — rules in app/services/site_stats.py. Any signed-in account may read the two aggregate
numbers (`get_current_user`); nothing else is returned, the answer is a few seconds old at most."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services import site_stats

router = APIRouter(prefix="/site-stats", tags=["Site statistics"])


@router.get("")
def stats(response: Response, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = f"private, max-age={site_stats.CACHE_SECONDS}"
    return site_stats.snapshot(db)
