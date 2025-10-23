"""
Health check utilities for system components
"""
import asyncio
import time
from typing import Dict, Any, List
import structlog
import httpx
from sqlalchemy import text

from src.core.database import get_db
from src.core.cache import get_redis
from src.core.config import get_settings

logger = structlog.get_logger(__name__)


class HealthChecker:
    """Comprehensive health check for system components."""
    
    def __init__(self):
        self.settings = get_settings()
    
    async def check_all_services(self) -> Dict[str, Any]:
        """Run comprehensive health checks on all services."""
        start_time = time.time()
        
        checks = {
            "database": await self.check_database(),
            "cache": await self.check_cache(),
            "llm_providers": await self.check_llm_providers(),
            "external_apis": await self.check_external_apis()
        }
        
        # Determine overall status
        overall_status = "healthy"
        failed_services = []
        
        for service, status in checks.items():
            if status["status"] != "healthy":
                overall_status = "unhealthy"
                failed_services.append(service)
        
        total_time = time.time() - start_time
        
        return {
            "status": overall_status,
            "timestamp": time.time(),
            "check_duration": total_time,
            "services": checks,
            "failed_services": failed_services
        }
    
    async def check_database(self) -> Dict[str, Any]:
        """Check database connectivity and performance."""
        try:
            start_time = time.time()
            
            # Get database session
            async for db in get_db():
                # Simple query to test connectivity
                result = await db.execute(text("SELECT 1"))
                await result.fetchone()
                
                response_time = time.time() - start_time
                
                return {
                    "status": "healthy",
                    "response_time": response_time,
                    "details": "Database connection successful"
                }
                
        except Exception as e:
            logger.error("Database health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "details": "Database connection failed"
            }
    
    async def check_cache(self) -> Dict[str, Any]:
        """Check Redis cache connectivity."""
        try:
            start_time = time.time()
            
            redis_client = await get_redis()
            
            # Test basic operations
            test_key = "health_check_test"
            test_value = "test_value"
            
            await redis_client.set(test_key, test_value, ex=60)
            retrieved_value = await redis_client.get(test_key)
            await redis_client.delete(test_key)
            
            if retrieved_value and retrieved_value.decode() == test_value:
                response_time = time.time() - start_time
                return {
                    "status": "healthy",
                    "response_time": response_time,
                    "details": "Redis cache operations successful"
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": "Cache value mismatch",
                    "details": "Redis cache not working correctly"
                }
                
        except Exception as e:
            logger.error("Cache health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "details": "Redis cache connection failed"
            }
    
    async def check_llm_providers(self) -> Dict[str, Any]:
        """Check LLM provider availability."""
        from src.services.llm_integrator import LLMIntegrator
        
        try:
            llm_integrator = LLMIntegrator()
            provider_status = {}
            
            # Test each available provider
            for provider_name in llm_integrator.providers.keys():
                try:
                    test_result = await llm_integrator.test_provider(provider_name)
                    provider_status[provider_name] = test_result
                except Exception as e:
                    provider_status[provider_name] = {
                        "status": "error",
                        "error": str(e)
                    }
            
            # Determine overall LLM health
            healthy_providers = [p for p, s in provider_status.items() if s["status"] == "success"]
            
            if healthy_providers:
                return {
                    "status": "healthy",
                    "details": f"{len(healthy_providers)} providers available",
                    "providers": provider_status
                }
            else:
                return {
                    "status": "unhealthy",
                    "details": "No LLM providers available",
                    "providers": provider_status
                }
                
        except Exception as e:
            logger.error("LLM providers health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "details": "Failed to check LLM providers"
            }
    
    async def check_external_apis(self) -> Dict[str, Any]:
        """Check external API connectivity."""
        api_status = {}
        
        # Test endpoints that don't require authentication
        test_endpoints = [
            {
                "name": "yahoo_finance",
                "url": "https://query1.finance.yahoo.com/v8/finance/chart/AAPL",
                "timeout": 5
            },
            {
                "name": "github",
                "url": "https://api.github.com/zen",
                "timeout": 5
            }
        ]
        
        async with httpx.AsyncClient() as client:
            for endpoint in test_endpoints:
                try:
                    start_time = time.time()
                    response = await client.get(
                        endpoint["url"],
                        timeout=endpoint["timeout"]
                    )
                    
                    response_time = time.time() - start_time
                    
                    if response.status_code == 200:
                        api_status[endpoint["name"]] = {
                            "status": "healthy",
                            "response_time": response_time
                        }
                    else:
                        api_status[endpoint["name"]] = {
                            "status": "degraded",
                            "status_code": response.status_code,
                            "response_time": response_time
                        }
                        
                except Exception as e:
                    api_status[endpoint["name"]] = {
                        "status": "unhealthy",
                        "error": str(e)
                    }
        
        # Determine overall external API health
        healthy_apis = [name for name, status in api_status.items() if status["status"] == "healthy"]
        
        if len(healthy_apis) >= len(test_endpoints) // 2:  # At least half should be healthy
            overall_status = "healthy"
        elif healthy_apis:
            overall_status = "degraded"
        else:
            overall_status = "unhealthy"
        
        return {
            "status": overall_status,
            "details": f"{len(healthy_apis)}/{len(test_endpoints)} APIs healthy",
            "apis": api_status
        }
    
    async def check_readiness(self) -> Dict[str, Any]:
        """Check if the service is ready to accept traffic."""
        # Basic readiness check - ensure core services are available
        try:
            db_check = await self.check_database()
            cache_check = await self.check_cache()
            
            if db_check["status"] == "healthy" and cache_check["status"] == "healthy":
                return {
                    "ready": True,
                    "details": "Core services are healthy"
                }
            else:
                return {
                    "ready": False,
                    "details": "Core services are not healthy"
                }
                
        except Exception as e:
            logger.error("Readiness check failed", error=str(e))
            return {
                "ready": False,
                "error": str(e)
            }
    
    async def check_liveness(self) -> Dict[str, Any]:
        """Check if the service is alive and responsive."""
        # Basic liveness check - the service is alive if it can respond
        return {
            "alive": True,
            "timestamp": time.time(),
            "details": "Service is responsive"
        }


# Global health checker instance
health_checker = HealthChecker()


def get_health_checker() -> HealthChecker:
    """Get the global health checker instance."""
    return health_checker
