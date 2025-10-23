"""
Health check endpoints
"""
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from src.core.database import get_db_session
from src.core.cache import get_cache
from src.core.exceptions import DatabaseError, CacheError

router = APIRouter()


@router.get("/")
async def basic_health_check():
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "market-research-backend",
        "version": "1.0.0",
    }


@router.get("/detailed")
async def detailed_health_check(db: AsyncSession = Depends(get_db_session)):
    """Detailed health check including database and cache status."""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "market-research-backend",
        "version": "1.0.0",
        "components": {}
    }
    
    # Check database
    try:
        result = await db.execute(text("SELECT 1"))
        await result.fetchone()
        health_status["components"]["database"] = {
            "status": "healthy",
            "response_time_ms": 0  # TODO: Add actual timing
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["components"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Check cache
    try:
        cache = await get_cache()
        await cache.ping()
        health_status["components"]["cache"] = {
            "status": "healthy",
            "response_time_ms": 0  # TODO: Add actual timing
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["components"]["cache"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    return health_status


@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db_session)):
    """Kubernetes readiness probe endpoint."""
    try:
        # Check database connection
        result = await db.execute(text("SELECT 1"))
        await result.fetchone()
        
        # Check cache connection
        cache = await get_cache()
        await cache.ping()
        
        return {"status": "ready"}
        
    except Exception as e:
        return {"status": "not ready", "error": str(e)}


@router.get("/live")
async def liveness_check():
    """Kubernetes liveness probe endpoint."""
    return {"status": "alive"}
