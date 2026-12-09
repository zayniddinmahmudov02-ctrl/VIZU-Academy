"""VIZU Dialog API: AI voice conversations with VIZU-Bot. Routers are mounted in app/main.py (_ALL_ROUTERS)."""

from app.api.dialog.router import admin_router, router

__all__ = ["admin_router", "router"]
