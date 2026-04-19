from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.api.routes.internal_knowledge import router as internal_knowledge_router
from app.api.routes.realtime import router as realtime_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(internal_knowledge_router)
api_router.include_router(realtime_router)
