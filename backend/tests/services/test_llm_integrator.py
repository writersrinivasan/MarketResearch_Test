"""
Tests for LLM Integrator service
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import openai

from src.services.llm_integrator import LLMIntegrator
from src.core.exceptions import LLMError


class TestLLMIntegrator:
    """Test LLM Integrator service."""
    
    @pytest.fixture
    def llm_integrator(self):
        """Create LLM Integrator instance."""
        return LLMIntegrator()
    
    @pytest.fixture
    def sample_query_data(self):
        """Sample query data for testing."""
        return {
            "query_text": "What are the latest trends in AI?",
            "domain": "technology",
            "context": {
                "user_preferences": {"detail_level": "comprehensive"},
                "previous_queries": []
            }
        }
    
    async def test_generate_response_openai_success(self, llm_integrator, sample_query_data):
        """Test successful OpenAI response generation."""
        with patch('openai.ChatCompletion.acreate') as mock_openai:
            mock_response = MagicMock()
            mock_response.choices = [
                MagicMock(message=MagicMock(content="AI trends include machine learning advancements..."))
            ]
            mock_response.usage = MagicMock(
                prompt_tokens=100,
                completion_tokens=200,
                total_tokens=300
            )
            mock_openai.return_value = mock_response
            
            result = await llm_integrator.generate_response(
                sample_query_data, 
                provider="openai", 
                model="gpt-4"
            )
            
            assert "response" in result
            assert "metadata" in result
            assert result["metadata"]["model"] == "gpt-4"
            assert result["metadata"]["provider"] == "openai"
            assert "token_usage" in result["metadata"]
    
    async def test_generate_response_mock_provider(self, llm_integrator, sample_query_data):
        """Test mock provider response generation."""
        result = await llm_integrator.generate_response(
            sample_query_data,
            provider="mock",
            model="mock-model"
        )
        
        assert "response" in result
        assert "metadata" in result
        assert result["metadata"]["provider"] == "mock"
        assert isinstance(result["response"], str)
        assert len(result["response"]) > 0
    
    async def test_generate_response_invalid_provider(self, llm_integrator, sample_query_data):
        """Test response generation with invalid provider."""
        with pytest.raises(LLMError) as exc_info:
            await llm_integrator.generate_response(
                sample_query_data,
                provider="invalid_provider"
            )
        
        assert "Unsupported LLM provider" in str(exc_info.value)
    
    async def test_generate_response_openai_error(self, llm_integrator, sample_query_data):
        """Test OpenAI API error handling."""
        with patch('openai.ChatCompletion.acreate') as mock_openai:
            mock_openai.side_effect = openai.error.RateLimitError("Rate limit exceeded")
            
            with pytest.raises(LLMError) as exc_info:
                await llm_integrator.generate_response(
                    sample_query_data,
                    provider="openai"
                )
            
            assert "OpenAI API error" in str(exc_info.value)
    
    async def test_build_prompt_basic(self, llm_integrator):
        """Test basic prompt building."""
        query_data = {
            "query_text": "Test query",
            "domain": "technology"
        }
        
        prompt = llm_integrator._build_prompt(query_data)
        
        assert isinstance(prompt, str)
        assert "Test query" in prompt
        assert len(prompt) > len(query_data["query_text"])  # Should include system prompt
    
    async def test_build_prompt_with_context(self, llm_integrator):
        """Test prompt building with context."""
        query_data = {
            "query_text": "Test query",
            "domain": "technology",
            "context": {
                "data_sources": ["source1", "source2"],
                "user_preferences": {"detail_level": "detailed"}
            }
        }
        
        prompt = llm_integrator._build_prompt(query_data)
        
        assert "Test query" in prompt
        assert "technology" in prompt.lower()
    
    async def test_build_prompt_different_domains(self, llm_integrator):
        """Test prompt building for different domains."""
        domains = ["technology", "healthcare", "finance", "retail", "automotive"]
        
        for domain in domains:
            query_data = {
                "query_text": f"Test query about {domain}",
                "domain": domain
            }
            
            prompt = llm_integrator._build_prompt(query_data)
            assert isinstance(prompt, str)
            assert len(prompt) > 0
    
    @patch('openai.ChatCompletion.acreate')
    async def test_openai_integration_parameters(self, mock_openai, llm_integrator, sample_query_data):
        """Test OpenAI integration with various parameters."""
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content="Test response"))
        ]
        mock_response.usage = MagicMock(
            prompt_tokens=50,
            completion_tokens=100,
            total_tokens=150
        )
        mock_openai.return_value = mock_response
        
        await llm_integrator.generate_response(
            sample_query_data,
            provider="openai",
            model="gpt-3.5-turbo",
            temperature=0.7,
            max_tokens=1000
        )
        
        # Verify the call was made with correct parameters
        mock_openai.assert_called_once()
        call_kwargs = mock_openai.call_args[1]
        assert call_kwargs["model"] == "gpt-3.5-turbo"
        assert call_kwargs["temperature"] == 0.7
        assert call_kwargs["max_tokens"] == 1000
    
    async def test_format_response_basic(self, llm_integrator):
        """Test basic response formatting."""
        raw_response = "This is a test response with insights and analysis."
        metadata = {"model": "gpt-4", "provider": "openai"}
        
        formatted = llm_integrator._format_response(raw_response, metadata)
        
        assert "response" in formatted
        assert "metadata" in formatted
        assert formatted["response"] == raw_response
        assert formatted["metadata"] == metadata
    
    async def test_format_response_with_confidence(self, llm_integrator):
        """Test response formatting with confidence calculation."""
        raw_response = "Detailed analysis with multiple data points and sources."
        metadata = {"model": "gpt-4", "provider": "openai"}
        
        formatted = llm_integrator._format_response(raw_response, metadata)
        
        assert "confidence" in formatted["metadata"]
        assert isinstance(formatted["metadata"]["confidence"], float)
        assert 0 <= formatted["metadata"]["confidence"] <= 1
    
    async def test_calculate_confidence_high_quality(self, llm_integrator):
        """Test confidence calculation for high-quality response."""
        high_quality_response = """
        Based on comprehensive market analysis, here are the key findings:
        
        1. Market growth is projected at 15% annually
        2. Key drivers include technological advancement and regulatory support
        3. Major challenges involve supply chain constraints
        
        Sources: Industry reports, market surveys, expert interviews
        Confidence: High due to multiple data sources and consistent findings
        """
        
        confidence = llm_integrator._calculate_confidence(high_quality_response)
        assert confidence > 0.7  # Should have high confidence
    
    async def test_calculate_confidence_low_quality(self, llm_integrator):
        """Test confidence calculation for low-quality response."""
        low_quality_response = "Maybe some trends exist."
        
        confidence = llm_integrator._calculate_confidence(low_quality_response)
        assert confidence < 0.5  # Should have low confidence
    
    async def test_get_available_models(self, llm_integrator):
        """Test getting available models."""
        models = llm_integrator.get_available_models("openai")
        
        assert isinstance(models, list)
        assert len(models) > 0
        assert "gpt-4" in models or "gpt-3.5-turbo" in models
    
    async def test_get_available_models_invalid_provider(self, llm_integrator):
        """Test getting models for invalid provider."""
        with pytest.raises(LLMError):
            llm_integrator.get_available_models("invalid_provider")
    
    async def test_validate_query_data_valid(self, llm_integrator, sample_query_data):
        """Test query data validation with valid data."""
        # Should not raise any exception
        llm_integrator._validate_query_data(sample_query_data)
    
    async def test_validate_query_data_missing_text(self, llm_integrator):
        """Test query data validation with missing query text."""
        invalid_data = {"domain": "technology"}
        
        with pytest.raises(LLMError):
            llm_integrator._validate_query_data(invalid_data)
    
    async def test_validate_query_data_empty_text(self, llm_integrator):
        """Test query data validation with empty query text."""
        invalid_data = {"query_text": "", "domain": "technology"}
        
        with pytest.raises(LLMError):
            llm_integrator._validate_query_data(invalid_data)
    
    @patch('src.services.llm_integrator.logger')
    async def test_error_logging(self, mock_logger, llm_integrator, sample_query_data):
        """Test that errors are properly logged."""
        with patch('openai.ChatCompletion.acreate') as mock_openai:
            mock_openai.side_effect = Exception("Test error")
            
            with pytest.raises(LLMError):
                await llm_integrator.generate_response(sample_query_data, provider="openai")
            
            # Verify error was logged
            mock_logger.error.assert_called()
