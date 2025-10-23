"""
Database models for Market Research AI Backend
"""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Float, Boolean, Index
from sqlalchemy.dialects.postgresql import UUID
import uuid

from src.core.database import Base


class User(Base):
    """User model for authentication and authorization."""
    
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    
    # User preferences and settings
    preferences = Column(JSON, default=dict, nullable=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_login = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<User {self.username}>"


class ResearchQuery(Base):
    """Model for storing research queries and their metadata."""
    
    __tablename__ = "research_queries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Query content
    query_text = Column(Text, nullable=False)
    domain = Column(String(100), nullable=True, index=True)
    intent = Column(String(100), nullable=True, index=True)
    
    # Processing metadata
    status = Column(String(50), default="pending", nullable=False, index=True)  # pending, processing, completed, failed
    processing_time = Column(Float, nullable=True)
    tokens_used = Column(Integer, default=0, nullable=False)
    
    # Results
    response_data = Column(JSON, nullable=True)
    confidence_score = Column(Float, nullable=True)
    sources_count = Column(Integer, default=0, nullable=False)
    
    # Cache information
    cache_key = Column(String(255), nullable=True, index=True)
    cached_response = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_user_created', 'user_id', 'created_at'),
        Index('idx_status_created', 'status', 'created_at'),
        Index('idx_domain_created', 'domain', 'created_at'),
    )
    
    def __repr__(self):
        return f"<ResearchQuery {self.id}>"


class LLMResponse(Base):
    """Model for storing LLM responses and analytics."""
    
    __tablename__ = "llm_responses"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # LLM details
    provider = Column(String(50), nullable=False, index=True)  # openai, anthropic, google, etc.
    model_name = Column(String(100), nullable=False)
    
    # Request/Response data
    prompt = Column(Text, nullable=False)
    response_content = Column(Text, nullable=False)
    
    # Metrics
    tokens_input = Column(Integer, default=0, nullable=False)
    tokens_output = Column(Integer, default=0, nullable=False)
    response_time = Column(Float, nullable=False)
    cost_estimate = Column(Float, default=0.0, nullable=False)
    confidence_score = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_query_provider', 'query_id', 'provider'),
        Index('idx_provider_created', 'provider', 'created_at'),
    )
    
    def __repr__(self):
        return f"<LLMResponse {self.provider}:{self.model_name}>"


class DataSource(Base):
    """Model for tracking external data sources and their usage."""
    
    __tablename__ = "data_sources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Source information
    source_name = Column(String(100), nullable=False, index=True)
    source_type = Column(String(50), nullable=False, index=True)  # api, scraper, database, etc.
    endpoint = Column(String(500), nullable=True)
    
    # Request/Response data
    request_params = Column(JSON, nullable=True)
    response_data = Column(JSON, nullable=True)
    
    # Metrics
    response_time = Column(Float, nullable=True)
    data_points_retrieved = Column(Integer, default=0, nullable=False)
    success = Column(Boolean, default=True, nullable=False)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_query_source', 'query_id', 'source_name'),
        Index('idx_source_success', 'source_name', 'success', 'created_at'),
    )
    
    def __repr__(self):
        return f"<DataSource {self.source_name}>"


class AuditLog(Base):
    """Model for audit logging and compliance tracking."""
    
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Event details
    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(String(255), nullable=True)
    
    # Request details
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(Text, nullable=True)
    session_id = Column(String(255), nullable=True)
    
    # Event data
    event_data = Column(JSON, nullable=True)
    outcome = Column(String(50), default="success", nullable=False)  # success, failure, error
    error_message = Column(Text, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Indexes for compliance queries
    __table_args__ = (
        Index('idx_event_user_time', 'event_type', 'user_id', 'created_at'),
        Index('idx_resource_time', 'resource_type', 'resource_id', 'created_at'),
        Index('idx_outcome_time', 'outcome', 'created_at'),
    )
    
    def __repr__(self):
        return f"<AuditLog {self.event_type}>"


class SystemMetrics(Base):
    """Model for storing system performance metrics."""
    
    __tablename__ = "system_metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Metric details
    metric_name = Column(String(100), nullable=False, index=True)
    metric_type = Column(String(50), nullable=False)  # counter, gauge, histogram, etc.
    value = Column(Float, nullable=False)
    
    # Labels/dimensions
    labels = Column(JSON, default=dict, nullable=False)
    
    # Timestamp
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Indexes for time-series queries
    __table_args__ = (
        Index('idx_metric_time', 'metric_name', 'timestamp'),
        Index('idx_type_time', 'metric_type', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<SystemMetrics {self.metric_name}:{self.value}>"
