"""FastAPI API routers package"""
from fastapi import APIRouter
from .routes_analysis import router as analysis_router
from .routes_reports import router as reports_router
from .routes_verification import router as verification_router
from .routes_history import router as history_router

api_router = APIRouter(prefix="/api/v1")
# Notice: analysis_router and history_router both use prefix="/analyses",
# so history_router (GET /analyses) and analysis_router (POST /analyses, GET /analyses/{id}) merge cleanly!
api_router.include_router(history_router)
api_router.include_router(analysis_router)
api_router.include_router(reports_router)
api_router.include_router(verification_router)

__all__ = ["api_router"]
