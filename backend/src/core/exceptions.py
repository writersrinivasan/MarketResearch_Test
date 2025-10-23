"""
Custom exceptions for Market Research AI Backend
"""
from typing import Any, Dict, Optional


class MarketResearchException(Exception):
    """Base exception for Market Research AI Backend."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "unknown_error",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}


class ValidationError(MarketResearchException):
    """Validation error exception."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="validation_error",
            status_code=422,
            details=details,
        )


class AuthenticationError(MarketResearchException):
    """Authentication error exception."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            message=message,
            error_code="authentication_error",
            status_code=401,
        )


class AuthorizationError(MarketResearchException):
    """Authorization error exception."""
    
    def __init__(self, message: str = "Access denied"):
        super().__init__(
            message=message,
            error_code="authorization_error",
            status_code=403,
        )


class NotFoundError(MarketResearchException):
    """Resource not found exception."""
    
    def __init__(self, message: str, resource_type: str = "resource"):
        super().__init__(
            message=message,
            error_code="not_found",
            status_code=404,
            details={"resource_type": resource_type},
        )


class RateLimitError(MarketResearchException):
    """Rate limit exceeded exception."""
    
    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(
            message=message,
            error_code="rate_limit_exceeded",
            status_code=429,
        )


class ExternalAPIError(MarketResearchException):
    """External API error exception."""
    
    def __init__(self, message: str, api_name: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="external_api_error",
            status_code=502,
            details={**(details or {}), "api_name": api_name},
        )


class LLMError(MarketResearchException):
    """LLM processing error exception."""
    
    def __init__(self, message: str, provider: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="llm_error",
            status_code=502,
            details={**(details or {}), "provider": provider},
        )


class QueryProcessingError(MarketResearchException):
    """Query processing error exception."""
    
    def __init__(self, message: str, query_id: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="query_processing_error",
            status_code=500,
            details={**(details or {}), "query_id": query_id},
        )


class DatabaseError(MarketResearchException):
    """Database error exception."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="database_error",
            status_code=500,
            details=details,
        )


class CacheError(MarketResearchException):
    """Cache error exception."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="cache_error",
            status_code=500,
            details=details,
        )
