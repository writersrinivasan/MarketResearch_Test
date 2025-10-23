"""
Query Orchestrator Service - Central coordinator for research queries
"""
import asyncio
import time
from datetime import datetime
from typing import Dict, Any, Optional, List
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.core.database import get_db_session
from src.core.cache import cache_manager
from src.models import ResearchQuery
from src.services.domain_selector import DomainSelector
from src.services.llm_integrator import LLMIntegrator
from src.services.data_retriever import DataRetriever
from src.services.response_synthesizer import ResponseSynthesizer
from src.core.exceptions import QueryProcessingError

logger = structlog.get_logger(__name__)


class QueryOrchestrator:
    """Central orchestrator for processing research queries."""
    
    def __init__(self):
        self.domain_selector = DomainSelector()
        self.llm_integrator = LLMIntegrator()
        self.data_retriever = DataRetriever()
        self.response_synthesizer = ResponseSynthesizer()
    
    async def process_query(
        self,
        query_id: str,
        query_text: str,
        user_id: str,
        domain_hint: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a research query through the complete pipeline.
        
        Args:
            query_id: Unique identifier for the query
            query_text: The research question text
            user_id: ID of the user submitting the query
            domain_hint: Optional domain hint to guide processing
            
        Returns:
            Dict containing the processed results and metadata
        """
        start_time = time.time()
        
        try:
            logger.info(
                "Starting query processing",
                query_id=query_id,
                user_id=user_id,
                query_length=len(query_text),
                domain_hint=domain_hint
            )
            
            # Update query status
            await self._update_query_status(query_id, "processing")
            
            # Step 1: Domain classification and intent analysis
            domain_config = await self.domain_selector.classify_domain(
                query_text, domain_hint
            )
            
            logger.info(
                "Domain classification completed",
                query_id=query_id,
                domain=domain_config["domain"],
                confidence=domain_config.get("confidence", 0)
            )
            
            # Step 2: Parallel data gathering
            tasks = [
                self.data_retriever.fetch_structured_data(query_text, domain_config),
                self.data_retriever.fetch_market_data(query_text, domain_config),
                self.data_retriever.fetch_news_data(query_text, domain_config),
            ]
            
            retrieved_data = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter out exceptions and combine successful results
            combined_data = []
            for data in retrieved_data:
                if isinstance(data, Exception):
                    logger.warning("Data retrieval failed", error=str(data))
                else:
                    combined_data.extend(data if isinstance(data, list) else [data])
            
            logger.info(
                "Data retrieval completed",
                query_id=query_id,
                sources_count=len(combined_data)
            )
            
            # Step 3: LLM processing with context
            llm_responses = await self.llm_integrator.process_with_multiple_models(
                query_text=query_text,
                domain_config=domain_config,
                retrieved_data=combined_data
            )
            
            logger.info(
                "LLM processing completed",
                query_id=query_id,
                models_used=len(llm_responses),
                total_tokens=sum(r.get("tokens_used", 0) for r in llm_responses)
            )
            
            # Step 4: Response synthesis
            final_response = await self.response_synthesizer.synthesize_response(
                query_text=query_text,
                domain_config=domain_config,
                llm_responses=llm_responses,
                retrieved_data=combined_data
            )
            
            processing_time = time.time() - start_time
            
            # Step 5: Update query with results
            await self._update_query_results(
                query_id=query_id,
                response_data=final_response,
                processing_time=processing_time,
                domain=domain_config["domain"],
                sources_count=len(combined_data),
                confidence_score=final_response.get("confidence_score", 0)
            )
            
            # Step 6: Cache the result
            if final_response.get("confidence_score", 0) > 0.7:  # Only cache high-confidence results
                cache_key = cache_manager.generate_cache_key(
                    "query", query_text, domain_config["domain"]
                )
                await cache_manager.set(cache_key, final_response, ttl=1800)  # 30 minutes
            
            logger.info(
                "Query processing completed successfully",
                query_id=query_id,
                processing_time=processing_time,
                confidence_score=final_response.get("confidence_score", 0)
            )
            
            return {
                "query_id": query_id,
                "status": "completed",
                "processing_time": processing_time,
                "response": final_response,
                "metadata": {
                    "domain": domain_config["domain"],
                    "sources_consulted": len(combined_data),
                    "models_used": len(llm_responses),
                    "cache_key": cache_key if final_response.get("confidence_score", 0) > 0.7 else None
                }
            }
            
        except Exception as e:
            processing_time = time.time() - start_time
            
            logger.error(
                "Query processing failed",
                query_id=query_id,
                error=str(e),
                processing_time=processing_time,
                exc_info=True
            )
            
            # Update query status to failed
            await self._update_query_status(query_id, "failed", str(e))
            
            raise QueryProcessingError(
                f"Failed to process query: {str(e)}",
                query_id=query_id,
                details={"processing_time": processing_time}
            )
    
    async def _update_query_status(
        self,
        query_id: str,
        status: str,
        error_message: Optional[str] = None
    ):
        """Update query status in database."""
        try:
            async for db in get_db_session():
                result = await db.execute(
                    select(ResearchQuery).where(ResearchQuery.id == query_id)
                )
                query = result.scalar_one_or_none()
                
                if query:
                    query.status = status
                    query.updated_at = datetime.utcnow()
                    
                    if status == "failed" and error_message:
                        query.response_data = {"error": error_message}
                    
                    await db.commit()
                break
                
        except Exception as e:
            logger.error("Failed to update query status", query_id=query_id, error=str(e))
    
    async def _update_query_results(
        self,
        query_id: str,
        response_data: Dict[str, Any],
        processing_time: float,
        domain: str,
        sources_count: int,
        confidence_score: float
    ):
        """Update query with processing results."""
        try:
            async for db in get_db_session():
                result = await db.execute(
                    select(ResearchQuery).where(ResearchQuery.id == query_id)
                )
                query = result.scalar_one_or_none()
                
                if query:
                    query.status = "completed"
                    query.response_data = response_data
                    query.processing_time = processing_time
                    query.domain = domain
                    query.sources_count = sources_count
                    query.confidence_score = confidence_score
                    query.completed_at = datetime.utcnow()
                    query.updated_at = datetime.utcnow()
                    
                    await db.commit()
                break
                
        except Exception as e:
            logger.error("Failed to update query results", query_id=query_id, error=str(e))
    
    async def get_query_status(self, query_id: str) -> Dict[str, Any]:
        """Get current status of a query."""
        try:
            async for db in get_db_session():
                result = await db.execute(
                    select(ResearchQuery).where(ResearchQuery.id == query_id)
                )
                query = result.scalar_one_or_none()
                
                if not query:
                    return {"status": "not_found"}
                
                return {
                    "status": query.status,
                    "processing_time": query.processing_time,
                    "confidence_score": query.confidence_score,
                    "sources_count": query.sources_count,
                    "created_at": query.created_at.isoformat(),
                    "updated_at": query.updated_at.isoformat(),
                    "completed_at": query.completed_at.isoformat() if query.completed_at else None
                }
                
        except Exception as e:
            logger.error("Failed to get query status", query_id=query_id, error=str(e))
            return {"status": "error", "error": str(e)}
