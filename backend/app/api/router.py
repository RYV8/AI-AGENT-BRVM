from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.academy import admin_router as academy_admin_router
from app.api.routes.academy import learner_router as academy_learner_router
from app.api.routes.app_v1 import router as app_v1_router
from app.api.routes.billing import router as billing_router
from app.api.routes.health import router as health_router
from app.api.routes.observability import router as observability_router
from app.api.routes.internal_knowledge import router as internal_knowledge_router
from app.api.routes.realtime import router as realtime_router
from app.api.routes.v1 import router as v1_router
from app.api.routes.whatsapp import router as whatsapp_router
from app.api.routes.ws import router as ws_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(academy_learner_router)
api_router.include_router(academy_admin_router)
api_router.include_router(app_v1_router)
api_router.include_router(billing_router)
api_router.include_router(health_router)
api_router.include_router(observability_router)
api_router.include_router(internal_knowledge_router)
api_router.include_router(realtime_router)
api_router.include_router(v1_router)
api_router.include_router(whatsapp_router)
api_router.include_router(ws_router)
