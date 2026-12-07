"""Games API: Shashka (online checkers) and Kreuzwortraetsel (A1 crossword adventure). Routers are mounted in app/main.py (_ALL_ROUTERS)."""

from app.api.games.crossword import admin_router as crossword_admin_router
from app.api.games.crossword import router as crossword_router
from app.api.games.router import admin_router, router

__all__ = ["admin_router", "crossword_admin_router", "crossword_router", "router"]
