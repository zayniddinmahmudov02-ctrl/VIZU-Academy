from sqlalchemy.orm import sessionmaker

from app.db.database import engine, worker_engine


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)

# Sessions of the background workers: a pool of their own (see app.db.database.worker_engine).
WorkerSessionLocal = sessionmaker(
    bind=worker_engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)
from sqlalchemy.orm import Session


def get_db():
    db: Session = SessionLocal()
    db.info["request_scoped"] = True  # this dependency owns the session: release_db() may hand its connection back early
    try:
        yield db
    finally:
        db.close()


def release_db(db: Session) -> None:
    """Give the pooled DB connection back right now, e.g. before a file is streamed to a (slow) client.

    get_db closes its session only after the whole response has been sent, so an endpoint that streams a file would otherwise keep
    one pool connection (and its open transaction) busy for the entire download. Call it as the last DB step of such an endpoint.
    Only sessions that get_db created are closed: a session a test or a caller handed in is theirs and stays usable."""
    if db.info.get("request_scoped"):
        db.close()