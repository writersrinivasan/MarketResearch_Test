"""
Tests for Domain Selector service
"""
import pytest
from unittest.mock import AsyncMock, patch
import uuid

from src.services.domain_selector import DomainSelector


class TestDomainSelector:
    """Test Domain Selector service."""
    
    @pytest.fixture
    def domain_selector(self):
        """Create Domain Selector instance."""
        return DomainSelector()
    
    def test_domain_keywords(self, domain_selector):
        """Test that domain keywords are properly defined."""
        keywords = domain_selector.domain_keywords
        assert isinstance(keywords, dict)
        assert len(keywords) > 0
        
        # Check some expected domains
        expected_domains = ["technology", "healthcare", "automotive", "finance", "retail"]
        for domain in expected_domains:
            assert domain in keywords
    
    async def test_select_domain_technology(self, domain_selector):
        """Test domain selection for technology queries."""
        query_text = "What are the latest trends in artificial intelligence and machine learning?"
        
        result = await domain_selector.select_domain(query_text)
        
        assert "domain" in result
        assert "confidence" in result
        assert "sub_domains" in result
        assert result["domain"] == "technology"
        assert isinstance(result["confidence"], float)
        assert 0 <= result["confidence"] <= 1
    
    async def test_select_domain_healthcare(self, domain_selector):
        """Test domain selection for healthcare queries."""
        query_text = "Analyze the pharmaceutical market for cancer treatment drugs"
        
        result = await domain_selector.select_domain(query_text)
        
        assert result["domain"] == "healthcare"
        assert isinstance(result["sub_domains"], list)
    
    async def test_select_domain_automotive(self, domain_selector):
        """Test domain selection for automotive queries."""
        query_text = "Electric vehicle adoption rates in European markets"
        
        result = await domain_selector.select_domain(query_text)
        
        assert result["domain"] == "automotive"
    
    async def test_select_domain_finance(self, domain_selector):
        """Test domain selection for finance queries."""
        query_text = "Investment trends in cryptocurrency and blockchain technology"
        
        result = await domain_selector.select_domain(query_text)
        
        assert result["domain"] in ["finance", "technology"]  # Could be either
    
    async def test_select_domain_retail(self, domain_selector):
        """Test domain selection for retail queries."""
        query_text = "E-commerce consumer behavior during holiday shopping seasons"
        
        result = await domain_selector.select_domain(query_text)
        
        assert result["domain"] == "retail"
    
    async def test_select_domain_ambiguous_query(self, domain_selector):
        """Test domain selection for ambiguous queries."""
        query_text = "Market analysis of innovative solutions"  # Very general
        
        result = await domain_selector.select_domain(query_text)
        
        assert "domain" in result
        assert result["confidence"] <= 0.7  # Should have lower confidence
    
    async def test_select_domain_empty_query(self, domain_selector):
        """Test domain selection for empty query."""
        query_text = ""
        
        result = await domain_selector.select_domain(query_text)
        
        assert result["domain"] == "general"
        assert result["confidence"] == 0.0
    
    async def test_select_domain_unknown_domain(self, domain_selector):
        """Test domain selection for unknown domain."""
        query_text = "Analyze the market for exotic pet food in Madagascar"
        
        result = await domain_selector.select_domain(query_text)
        
        # Should default to general or make a best guess
        assert "domain" in result
        assert isinstance(result["confidence"], float)
    
    async def test_calculate_domain_score(self, domain_selector):
        """Test domain score calculation."""
        query_text = "artificial intelligence machine learning technology"
        domain_keywords = ["artificial", "intelligence", "machine", "learning", "technology"]
        
        score = domain_selector._calculate_domain_score(query_text, domain_keywords)
        
        assert isinstance(score, float)
        assert score > 0.8  # Should be high since all keywords match
    
    async def test_calculate_domain_score_no_match(self, domain_selector):
        """Test domain score calculation with no matches."""
        query_text = "completely unrelated text"
        domain_keywords = ["artificial", "intelligence", "machine", "learning"]
        
        score = domain_selector._calculate_domain_score(query_text, domain_keywords)
        
        assert score == 0.0
    
    async def test_calculate_domain_score_partial_match(self, domain_selector):
        """Test domain score calculation with partial matches."""
        query_text = "artificial neural networks for data analysis"
        domain_keywords = ["artificial", "intelligence", "machine", "learning"]
        
        score = domain_selector._calculate_domain_score(query_text, domain_keywords)
        
        assert 0 < score < 1.0  # Should be between 0 and 1
    
    async def test_extract_sub_domains_technology(self, domain_selector):
        """Test sub-domain extraction for technology."""
        query_text = "artificial intelligence machine learning neural networks deep learning"
        
        sub_domains = domain_selector._extract_sub_domains("technology", query_text)
        
        assert isinstance(sub_domains, list)
        assert len(sub_domains) > 0
        expected_sub_domains = ["artificial_intelligence", "machine_learning", "neural_networks"]
        for sub_domain in expected_sub_domains:
            if sub_domain in domain_selector.sub_domain_mapping.get("technology", []):
                assert sub_domain in sub_domains
    
    async def test_extract_sub_domains_healthcare(self, domain_selector):
        """Test sub-domain extraction for healthcare."""
        query_text = "pharmaceutical drugs clinical trials medical devices"
        
        sub_domains = domain_selector._extract_sub_domains("healthcare", query_text)
        
        assert isinstance(sub_domains, list)
    
    async def test_extract_sub_domains_unknown_domain(self, domain_selector):
        """Test sub-domain extraction for unknown domain."""
        sub_domains = domain_selector._extract_sub_domains("unknown_domain", "some text")
        
        assert isinstance(sub_domains, list)
        assert len(sub_domains) == 0  # Should return empty list for unknown domain
    
    @patch('src.services.domain_selector.logger')
    async def test_logging(self, mock_logger, domain_selector):
        """Test that domain selection is properly logged."""
        query_text = "test query for logging"
        
        await domain_selector.select_domain(query_text)
        
        # Verify info logging was called
        mock_logger.info.assert_called()
    
    async def test_confidence_calculation_accuracy(self, domain_selector):
        """Test confidence calculation accuracy."""
        # High confidence case
        high_conf_query = "artificial intelligence machine learning deep learning neural networks"
        result_high = await domain_selector.select_domain(high_conf_query)
        
        # Low confidence case  
        low_conf_query = "general business analysis"
        result_low = await domain_selector.select_domain(low_conf_query)
        
        assert result_high["confidence"] > result_low["confidence"]
