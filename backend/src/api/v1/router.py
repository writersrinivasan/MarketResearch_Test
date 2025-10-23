"""
Main API router for version 1
"""
from fastapi import APIRouter

from src.api.v1.endpoints import queries, auth, health

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(health.router, prefix="/health", tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(queries.router, prefix="/queries", tags=["Research Queries"])
