"""
Prometheus metrics collection and exposure
"""
import time
from typing import Dict, Any
import psutil
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
import structlog

logger = structlog.get_logger(__name__)


# Prometheus metrics
REQUEST_COUNT = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('api_request_duration_seconds', 'API request duration', ['method', 'endpoint'])
ACTIVE_CONNECTIONS = Gauge('active_connections_total', 'Active database connections')
QUERY_PROCESSING_TIME = Histogram('query_processing_seconds', 'Query processing time', ['domain', 'provider'])
LLM_REQUESTS = Counter('llm_requests_total', 'Total LLM requests', ['provider', 'model', 'status'])
DATA_SOURCE_REQUESTS = Counter('data_source_requests_total', 'Data source requests', ['source', 'status'])

# System metrics
SYSTEM_CPU_USAGE = Gauge('system_cpu_usage_percent', 'System CPU usage percentage')
SYSTEM_MEMORY_USAGE = Gauge('system_memory_usage_bytes', 'System memory usage in bytes')
SYSTEM_MEMORY_AVAILABLE = Gauge('system_memory_available_bytes', 'System available memory in bytes')
SYSTEM_DISK_USAGE = Gauge('system_disk_usage_bytes', 'System disk usage in bytes')
SYSTEM_DISK_AVAILABLE = Gauge('system_disk_available_bytes', 'System available disk space in bytes')


class MetricsCollector:
    """Collects and manages application metrics."""
    
    def __init__(self):
        self.start_time = time.time()
        logger.info("Metrics collector initialized")
    
    def record_request(self, method: str, endpoint: str, status_code: int, duration: float):
        """Record API request metrics."""
        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=str(status_code)).inc()
        REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)
    
    def record_query_processing(self, domain: str, provider: str, duration: float):
        """Record query processing metrics."""
        QUERY_PROCESSING_TIME.labels(domain=domain, provider=provider).observe(duration)
    
    def record_llm_request(self, provider: str, model: str, status: str):
        """Record LLM request metrics."""
        LLM_REQUESTS.labels(provider=provider, model=model, status=status).inc()
    
    def record_data_source_request(self, source: str, status: str):
        """Record data source request metrics."""
        DATA_SOURCE_REQUESTS.labels(source=source, status=status).inc()
    
    def update_system_metrics(self):
        """Update system resource metrics."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=None)
            SYSTEM_CPU_USAGE.set(cpu_percent)
            
            # Memory usage
            memory = psutil.virtual_memory()
            SYSTEM_MEMORY_USAGE.set(memory.used)
            SYSTEM_MEMORY_AVAILABLE.set(memory.available)
            
            # Disk usage
            disk = psutil.disk_usage('/')
            SYSTEM_DISK_USAGE.set(disk.used)
            SYSTEM_DISK_AVAILABLE.set(disk.free)
            
        except Exception as e:
            logger.error("Failed to update system metrics", error=str(e))
    
    def get_metrics_data(self) -> bytes:
        """Get Prometheus metrics data."""
        self.update_system_metrics()
        return generate_latest()
    
    def get_application_stats(self) -> Dict[str, Any]:
        """Get application-specific statistics."""
        uptime = time.time() - self.start_time
        
        return {
            "uptime_seconds": uptime,
            "uptime_formatted": self._format_uptime(uptime),
            "system": {
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').percent,
                "load_average": list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else None
            }
        }
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime in human-readable format."""
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        
        if days > 0:
            return f"{days}d {hours}h {minutes}m"
        elif hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"


# Global metrics collector instance
metrics_collector = MetricsCollector()


def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector instance."""
    return metrics_collector
