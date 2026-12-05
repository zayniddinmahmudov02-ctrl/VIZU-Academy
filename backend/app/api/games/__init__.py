"""Games API: VIZU Dame (online checkers). Routers are mounted in app/main.py (_ALL_ROUTERS)."""

from app.api.games.router import admin_router, router

__all__ = ["admin_router", "router"]
