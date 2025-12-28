"""API routes for the IRS 990 application."""

from fastapi import APIRouter

from app.api.routes import admin, companies, dataset, health

api_router = APIRouter()

api_router.include_router(health.router, prefix="/health", tags=["Health"])
api_router.include_router(companies.router, prefix="/companies", tags=["Companies"])
api_router.include_router(dataset.router, prefix="/dataset", tags=["Dataset"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
