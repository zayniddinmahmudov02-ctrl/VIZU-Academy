"""Public results ("VIZU Academy natijalari") - rules in app/services/about_statistics.py. No authentication on purpose: only aggregate counts and
metric definitions are returned (no names, ids or e-mails); the answer is a stored snapshot at most ABOUT_STATISTICS_CACHE_SECONDS old."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services import about_statistics

router = APIRouter(prefix="/public/statistics", tags=["Public statistics"])


@router.get("/about")
def about_statistics_snapshot(response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "public, max-age=60"
    return about_statistics.public_payload(db)
