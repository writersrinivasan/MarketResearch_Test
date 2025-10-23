"""
Research query endpoints - Core functionality
"""
from datetime import datetime
from typing import List, Optional
import uuid
import structlog
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from src.core.database import get_db_session
from src.core.cache import cache_manager
from src.models import User, ResearchQuery
from src.api.v1.endpoints.auth import get_current_active_user
from src.services.query_orchestrator import QueryOrchestrator
from src.core.exceptions import QueryProcessingError, ValidationError

logger = structlog.get_logger(__name__)

router = APIRouter()


# Pydantic models
class QueryRequest(BaseModel):
    query_text: str = Field(..., min_length=10, max_length=2000, description="The research query text")
    domain: Optional[str] = Field(None, description="Optional domain hint (healthcare, finance, technology, etc.)")
    priority: str = Field(default="normal", description="Query priority: low, normal, high")


class QueryResponse(BaseModel):
    id: str
    query_text: str
    status: str
    domain: Optional[str] = None
    processing_time: Optional[float] = None
    confidence_score: Optional[float] = None
    sources_count: int = 0
    response_data: Optional[dict] = None
    cached_response: bool = False
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class QuerySummary(BaseModel):
    id: str
    query_text: str
    status: str
    domain: Optional[str] = None
    confidence_score: Optional[float] = None
    cached_response: bool = False
    created_at: datetime
    
    class Config:
        from_attributes = True


# Initialize query orchestrator
query_orchestrator = QueryOrchestrator()


async def process_query_async(query_id: str, query_text: str, user_id: str, domain: Optional[str] = None):
    """Background task to process research query."""
    try:
        logger.info("Starting query processing", query_id=query_id, user_id=user_id)
        
        # Process the query using orchestrator
        result = await query_orchestrator.process_query(
            query_id=query_id,
            query_text=query_text,
            user_id=user_id,
            domain_hint=domain
        )
        
        logger.info("Query processing completed", query_id=query_id, processing_time=result.get("processing_time"))
        
    except Exception as e:
        logger.error("Query processing failed", query_id=query_id, error=str(e))
        # Update query status to failed in database
        # This would be handled by the orchestrator in a real implementation


@router.post("/", response_model=QueryResponse)
async def submit_query(
    query_request: QueryRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Submit a new research query for processing."""
    
    # Check for cached response first
    cache_key = cache_manager.generate_cache_key(
        "query", 
        query_request.query_text, 
        query_request.domain or "general"
    )
    
    cached_result = await cache_manager.get(cache_key)
    if cached_result:
        logger.info("Returning cached query result", cache_key=cache_key)
        
        # Create query record for tracking
        db_query = ResearchQuery(
            user_id=current_user.id,
            query_text=query_request.query_text,
            domain=query_request.domain,
            status="completed",
            response_data=cached_result,
            cache_key=cache_key,
            cached_response=True,
            completed_at=datetime.utcnow()
        )
        db.add(db_query)
        await db.commit()
        await db.refresh(db_query)
        
        return db_query
    
    # Create new query record
    query_id = str(uuid.uuid4())
    db_query = ResearchQuery(
        id=query_id,
        user_id=current_user.id,
        query_text=query_request.query_text,
        domain=query_request.domain,
        status="pending",
        cache_key=cache_key
    )
    
    db.add(db_query)
    await db.commit()
    await db.refresh(db_query)
    
    # Start background processing
    background_tasks.add_task(
        process_query_async,
        query_id,
        query_request.query_text,
        str(current_user.id),
        query_request.domain
    )
    
    logger.info("Query submitted for processing", query_id=query_id, user_id=str(current_user.id))
    
    return db_query


@router.get("/{query_id}", response_model=QueryResponse)
async def get_query(
    query_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Get a specific research query by ID."""
    
    result = await db.execute(
        select(ResearchQuery)
        .where(ResearchQuery.id == query_id)
        .where(ResearchQuery.user_id == current_user.id)
    )
    query = result.scalar_one_or_none()
    
    if not query:
        raise HTTPException(status_code=404, detail="Query not found")
    
    return query


@router.get("/", response_model=List[QuerySummary])
async def list_queries(
    skip: int = 0,
    limit: int = 50,
    status: Optional[str] = None,
    domain: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db_session)
):
    """List user's research queries with optional filtering."""
    
    query = select(ResearchQuery).where(ResearchQuery.user_id == current_user.id)
    
    # Apply filters
    if status:
        query = query.where(ResearchQuery.status == status)
    if domain:
        query = query.where(ResearchQuery.domain == domain)
    
    # Apply ordering and pagination
    query = query.order_by(desc(ResearchQuery.created_at)).offset(skip).limit(limit)
    
    result = await db.execute(query)
    queries = result.scalars().all()
    
    return queries


@router.delete("/{query_id}")
async def delete_query(
    query_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Delete a research query."""
    
    result = await db.execute(
        select(ResearchQuery)
        .where(ResearchQuery.id == query_id)
        .where(ResearchQuery.user_id == current_user.id)
    )
    query = result.scalar_one_or_none()
    
    if not query:
        raise HTTPException(status_code=404, detail="Query not found")
    
    await db.delete(query)
    await db.commit()
    
    logger.info("Query deleted", query_id=query_id, user_id=str(current_user.id))
    
    return {"message": "Query deleted successfully"}


@router.post("/{query_id}/reprocess")
async def reprocess_query(
    query_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Reprocess a research query (bypass cache)."""
    
    result = await db.execute(
        select(ResearchQuery)
        .where(ResearchQuery.id == query_id)
        .where(ResearchQuery.user_id == current_user.id)
    )
    query = result.scalar_one_or_none()
    
    if not query:
        raise HTTPException(status_code=404, detail="Query not found")
    
    # Reset query status
    query.status = "pending"
    query.cached_response = False
    query.response_data = None
    query.completed_at = None
    query.updated_at = datetime.utcnow()
    
    await db.commit()
    
    # Start background processing
    background_tasks.add_task(
        process_query_async,
        query_id,
        query.query_text,
        str(current_user.id),
        query.domain
    )
    
    logger.info("Query reprocessing started", query_id=query_id, user_id=str(current_user.id))
    
    return {"message": "Query reprocessing started", "query_id": query_id}
