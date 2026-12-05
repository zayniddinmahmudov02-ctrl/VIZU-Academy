from sqlalchemy import create_engine

from app.core.config import settings


DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{settings.DATABASE_USER}:"
    f"{settings.DATABASE_PASSWORD}@"
    f"{settings.DATABASE_HOST}:"
    f"{settings.DATABASE_PORT}/"
    f"{settings.DATABASE_NAME}"
)

# Web pool: 10 + 20 overflow connections (the SQLAlchemy default of 5 + 10 was used up by a handful of streaming downloads).
# pool_timeout stays short: a sync DB call that waits for a connection inside `async def` code blocks the event loop meanwhile.
engine = create_engine(
    DATABASE_URL,
    echo=settings.SQL_ECHO,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=10,
    pool_recycle=1800,
    future=True,
)

# Background workers (multilevel AI grading, special-lesson scheduler, song / subtitle jobs) get a pool of their own: they keep
# connections for a long time (an advisory-lock connection plus a session while an AI call runs) and must neither starve the web
# requests nor be starved by them. At most 6 at once: lock + session of the two scheduler loops (2 + 2), one each for songs / subtitles.
worker_engine = create_engine(
    DATABASE_URL,
    echo=settings.SQL_ECHO,
    pool_pre_ping=True,
    pool_size=4,
    max_overflow=4,
    pool_timeout=60,
    pool_recycle=1800,
    future=True,
)