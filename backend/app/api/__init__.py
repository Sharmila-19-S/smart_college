from fastapi import APIRouter

from app.api.analytics import router as analytics_router
from app.api.auth import router as auth_router
from app.api.control import router as control_router
from app.api.reports import router as reports_router
from app.api.system import router as system_router
from app.api.upload import router as upload_router
from app.api.zones import router as zones_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(system_router)
api_router.include_router(upload_router)
api_router.include_router(analytics_router)
api_router.include_router(zones_router)
api_router.include_router(control_router)
api_router.include_router(reports_router)
