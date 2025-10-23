"""
Configuration management for Market Research AI Backend
"""
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
import os


class Settings(BaseSettings):
    """Application settings configuration."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Application
    environment: str = Field(default="development", description="Environment (development, staging, production)")
    debug: bool = Field(default=True, description="Debug mode")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Server
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    
    # Security
    secret_key: str = Field(default="your-super-secret-key-change-in-production", description="Secret key for JWT tokens")
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30, description="Access token expiration in minutes")
    
    # CORS
    cors_origins: List[str] = Field(default=["http://localhost:3000", "http://localhost:8080"], description="CORS allowed origins")
    allowed_hosts: List[str] = Field(default=["localhost", "127.0.0.1", "0.0.0.0"], description="Allowed hosts")
    
    # Database
    database_url: str = Field(default="postgresql+asyncpg://mruser:mrpassword123@localhost:5432/market_research", description="Database URL")
    database_pool_size: int = Field(default=10, description="Database connection pool size")
    database_max_overflow: int = Field(default=20, description="Database max overflow connections")
    
    # Redis
    redis_url: str = Field(default="redis://:redispassword123@localhost:6379/0", description="Redis URL")
    redis_pool_size: int = Field(default=10, description="Redis connection pool size")
    
    # Rate Limiting
    rate_limit_requests: int = Field(default=100, description="Rate limit requests per minute")
    rate_limit_window: int = Field(default=60, description="Rate limit window in seconds")
    
    # LLM APIs
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    openai_organization: Optional[str] = Field(default=None, description="OpenAI organization ID")
    
    anthropic_api_key: Optional[str] = Field(default=None, description="Anthropic API key")
    
    google_api_key: Optional[str] = Field(default=None, description="Google AI API key")
    
    perplexity_api_key: Optional[str] = Field(default=None, description="Perplexity AI API key")
    
    # External APIs
    alpha_vantage_api_key: Optional[str] = Field(default=None, description="Alpha Vantage API key")
    news_api_key: Optional[str] = Field(default=None, description="News API key")
    
    # Caching
    cache_ttl_default: int = Field(default=3600, description="Default cache TTL in seconds")
    cache_ttl_queries: int = Field(default=1800, description="Query cache TTL in seconds")
    cache_ttl_market_data: int = Field(default=300, description="Market data cache TTL in seconds")
    
    # Query Processing
    max_concurrent_queries: int = Field(default=50, description="Maximum concurrent queries")
    query_timeout: int = Field(default=30, description="Query timeout in seconds")
    max_context_tokens: int = Field(default=4000, description="Maximum context tokens for LLM")
    
    # Monitoring
    enable_metrics: bool = Field(default=True, description="Enable Prometheus metrics")
    metrics_port: int = Field(default=9090, description="Metrics server port")
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment.lower() == "development"


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get application settings (singleton pattern)."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def init_settings() -> Settings:
    """Initialize settings (for testing purposes)."""
    global _settings
    _settings = Settings()
    return _settings
