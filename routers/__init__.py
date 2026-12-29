"""Combined domain API router for GripC0re."""

from fastapi import APIRouter

from .admin import router as admin_router
from .auth import router as auth_router
from .byok import router as byok_router
from .challenges import router as challenges_router
from .dossiers import router as dossiers_router
from .graphics import router as graphics_router
from .investigations import router as investigations_router
from .profiles import router as profiles_router

api_router = APIRouter()
for sub in (
    auth_router,
    profiles_router,
    dossiers_router,
    graphics_router,
    investigations_router,
    challenges_router,
    byok_router,
    admin_router,
):
    api_router.include_router(sub)

__all__ = ["api_router"]
