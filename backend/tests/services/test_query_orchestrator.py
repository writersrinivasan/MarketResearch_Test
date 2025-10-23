"""
Tests for Query Orchestrator service
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import uuid
from datetime import datetime

from src.services.query_orchestrator import QueryOrchestrator
from src.core.exceptions import ProcessingError, ValidationError


class TestQueryOrchestrator:
    """Test Query Orchestrator service."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create Query Orchestrator instance."""
        return QueryOrchestrator()
    
    @pytest.fixture
    def sample_query_data(self):
        """Sample query data for testing."""
        return {
            "query_id": str(uuid.uuid4()),
            "user_id": str(uuid.uuid4()),
            "query_text": "What are the latest trends in electric vehicle adoption?",
            "domain": "automotive",
            "intent": "trend_analysis",
            "parameters": {
                "region": "global",
                "time_frame": "2024"
            }
        }
    
    @patch('src.services.query_orchestrator.DomainSelector')
    @patch('src.services.query_orchestrator.LLMIntegrator')
    @patch('src.services.query_orchestrator.DataRetriever')
    @patch('src.services.query_orchestrator.ResponseSynthesizer')
    async def test_process_query_success(self, mock_synthesizer, mock_retriever, 
                                       mock_llm, mock_domain_selector, 
                                       orchestrator, sample_query_data):
        """Test successful query processing."""
        # Setup mocks
        mock_domain_instance = AsyncMock()
        mock_domain_selector.return_value = mock_domain_instance
        mock_domain_instance.select_domain.return_value = {
            "domain": "automotive", 
            "confidence": 0.9,
            "sub_domains": ["electric_vehicles", "market_trends"]
        }
        
        mock_llm_instance = AsyncMock()
        mock_llm.return_value = mock_llm_instance
        mock_llm_instance.generate_response.return_value = {
            "response": "Electric vehicle adoption is accelerating...",
            "confidence": 0.85,
            "model_used": "gpt-4"
        }
        
        mock_retriever_instance = AsyncMock()
        mock_retriever.return_value = mock_retriever_instance
        mock_retriever_instance.retrieve_data.return_value = {
            "sources": ["source1", "source2"],
            "data": [{"title": "EV Report", "content": "..."}]
        }
        
        mock_synthesizer_instance = AsyncMock()
        mock_synthesizer.return_value = mock_synthesizer_instance
        mock_synthesizer_instance.synthesize_response.return_value = {
            "final_response": "Comprehensive analysis...",
            "insights": ["Insight 1", "Insight 2"],
            "confidence": 0.88
        }
        
        # Execute
        result = await orchestrator.process_query(sample_query_data)
        
        # Assertions
        assert result is not None
        assert "status" in result
        assert "result" in result
        assert result["status"] == "completed"
        
        # Verify service calls
        mock_domain_instance.select_domain.assert_called_once()
        mock_llm_instance.generate_response.assert_called_once()
        mock_retriever_instance.retrieve_data.assert_called_once()
        mock_synthesizer_instance.synthesize_response.assert_called_once()
    
    async def test_process_query_invalid_data(self, orchestrator):
        """Test query processing with invalid data."""
        invalid_data = {
            "query_id": "invalid-uuid",
            "query_text": ""  # Empty query text
        }
        
        with pytest.raises(ValidationError):
            await orchestrator.process_query(invalid_data)
    
    @patch('src.services.query_orchestrator.DomainSelector')
    async def test_process_query_domain_selection_failure(self, mock_domain_selector, 
                                                        orchestrator, sample_query_data):
        """Test query processing when domain selection fails."""
        mock_domain_instance = AsyncMock()
        mock_domain_selector.return_value = mock_domain_instance
        mock_domain_instance.select_domain.side_effect = Exception("Domain selection failed")
        
        with pytest.raises(ProcessingError):
            await orchestrator.process_query(sample_query_data)
    
    @patch('src.services.query_orchestrator.DomainSelector')
    @patch('src.services.query_orchestrator.LLMIntegrator')
    async def test_process_query_llm_failure(self, mock_llm, mock_domain_selector, 
                                           orchestrator, sample_query_data):
        """Test query processing when LLM integration fails."""
        # Setup domain selector mock
        mock_domain_instance = AsyncMock()
        mock_domain_selector.return_value = mock_domain_instance
        mock_domain_instance.select_domain.return_value = {"domain": "automotive"}
        
        # Setup LLM mock to fail
        mock_llm_instance = AsyncMock()
        mock_llm.return_value = mock_llm_instance
        mock_llm_instance.generate_response.side_effect = Exception("LLM failed")
        
        with pytest.raises(ProcessingError):
            await orchestrator.process_query(sample_query_data)
    
    async def test_validate_query_data_valid(self, orchestrator, sample_query_data):
        """Test query data validation with valid data."""
        # Should not raise any exception
        orchestrator._validate_query_data(sample_query_data)
    
    async def test_validate_query_data_missing_fields(self, orchestrator):
        """Test query data validation with missing fields."""
        invalid_data = {
            "query_id": str(uuid.uuid4())
            # Missing required fields
        }
        
        with pytest.raises(ValidationError):
            orchestrator._validate_query_data(invalid_data)
    
    async def test_validate_query_data_invalid_uuid(self, orchestrator):
        """Test query data validation with invalid UUID."""
        invalid_data = {
            "query_id": "not-a-uuid",
            "user_id": str(uuid.uuid4()),
            "query_text": "Valid query text"
        }
        
        with pytest.raises(ValidationError):
            orchestrator._validate_query_data(invalid_data)
    
    @patch('src.services.query_orchestrator.logger')
    async def test_error_logging(self, mock_logger, orchestrator, sample_query_data):
        """Test that errors are properly logged."""
        with patch('src.services.query_orchestrator.DomainSelector') as mock_domain_selector:
            mock_domain_instance = AsyncMock()
            mock_domain_selector.return_value = mock_domain_instance
            mock_domain_instance.select_domain.side_effect = Exception("Test error")
            
            with pytest.raises(ProcessingError):
                await orchestrator.process_query(sample_query_data)
            
            # Verify error was logged
            mock_logger.error.assert_called()
    
    async def test_query_status_tracking(self, orchestrator):
        """Test query status tracking functionality."""
        query_id = str(uuid.uuid4())
        
        # Initially no status
        status = orchestrator.get_query_status(query_id)
        assert status is None
        
        # Set status
        orchestrator._update_query_status(query_id, "processing")
        status = orchestrator.get_query_status(query_id)
        assert status == "processing"
        
        # Update status
        orchestrator._update_query_status(query_id, "completed")
        status = orchestrator.get_query_status(query_id)
        assert status == "completed"
