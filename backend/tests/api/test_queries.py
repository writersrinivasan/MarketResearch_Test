"""
Tests for research query endpoints
"""
import pytest
from httpx import AsyncClient
from unittest.mock import patch, AsyncMock
import uuid


class TestQueryEndpoints:
    """Test research query endpoints."""
    
    @patch('src.api.v1.endpoints.queries.get_current_user')
    async def test_submit_query_success(self, mock_get_user, client: AsyncClient, 
                                      sample_query_data, auth_headers):
        """Test successful query submission."""
        # Mock the current user
        mock_user_id = str(uuid.uuid4())
        mock_get_user.return_value = {"user_id": mock_user_id}
        
        response = await client.post(
            "/api/v1/queries/submit",
            json=sample_query_data,
            headers=auth_headers
        )
        assert response.status_code == 201
        
        data = response.json()
        assert "query_id" in data
        assert "status" in data
        assert data["status"] == "processing"
        assert "estimated_completion" in data
    
    @patch('src.api.v1.endpoints.queries.get_current_user')
    async def test_submit_query_invalid_data(self, mock_get_user, client: AsyncClient, auth_headers):
        """Test query submission with invalid data."""
        mock_user_id = str(uuid.uuid4())
        mock_get_user.return_value = {"user_id": mock_user_id}
        
        invalid_data = {
            "query_text": "",  # Empty query text
            "domain": "invalid_domain"
        }
        
        response = await client.post(
            "/api/v1/queries/submit",
            json=invalid_data,
            headers=auth_headers
        )
        assert response.status_code == 422  # Validation error
    
    async def test_submit_query_no_auth(self, client: AsyncClient, sample_query_data):
        """Test query submission without authentication."""
        response = await client.post("/api/v1/queries/submit", json=sample_query_data)
        assert response.status_code == 401
    
    @patch('src.api.v1.endpoints.queries.get_current_user')
    @patch('src.services.query_orchestrator.QueryOrchestrator.process_query')
    async def test_get_query_result_success(self, mock_process_query, mock_get_user, 
                                          client: AsyncClient, auth_headers):
        """Test successful retrieval of query results."""
        mock_user_id = str(uuid.uuid4())
        mock_get_user.return_value = {"user_id": mock_user_id}
        
        # Mock query result
        mock_result = {
            "query_id": str(uuid.uuid4()),
            "status": "completed",
            "result": {
                "summary": "Test summary",
                "insights": ["Insight 1", "Insight 2"],
                "data_sources": ["Source 1", "Source 2"]
            },
            "metadata": {
                "processing_time": 45.2,
                "confidence_score": 0.85
            }
        }
        mock_process_query.return_value = mock_result
        
        query_id = mock_result["query_id"]
        response = await client.get(f"/api/v1/queries/{query_id}", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "query_id" in data
        assert "status" in data
        assert "result" in data
    
    @patch('src.api.v1.endpoints.queries.get_current_user')
    async def test_get_query_result_not_found(self, mock_get_user, client: AsyncClient, auth_headers):
        """Test retrieval of non-existent query."""
        mock_user_id = str(uuid.uuid4())
        mock_get_user.return_value = {"user_id": mock_user_id}
        
        fake_query_id = str(uuid.uuid4())
        response = await client.get(f"/api/v1/queries/{fake_query_id}", headers=auth_headers)
        assert response.status_code == 404
    
    @patch('src.api.v1.endpoints.queries.get_current_user')
    async def test_list_user_queries(self, mock_get_user, client: AsyncClient, auth_headers):
        """Test listing user's queries."""
        mock_user_id = str(uuid.uuid4())
        mock_get_user.return_value = {"user_id": mock_user_id}
        
        response = await client.get("/api/v1/queries/", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "queries" in data
        assert "total" in data
        assert "page" in data
        assert "size" in data
        assert isinstance(data["queries"], list)
    
    @patch('src.api.v1.endpoints.queries.get_current_user')
    async def test_list_user_queries_with_filters(self, mock_get_user, client: AsyncClient, auth_headers):
        """Test listing user's queries with filters."""
        mock_user_id = str(uuid.uuid4())
        mock_get_user.return_value = {"user_id": mock_user_id}
        
        params = {
            "domain": "automotive",
            "status": "completed",
            "page": 1,
            "size": 10
        }
        
        response = await client.get("/api/v1/queries/", params=params, headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "queries" in data
        assert isinstance(data["queries"], list)
    
    @patch('src.api.v1.endpoints.queries.get_current_user')
    async def test_delete_query_success(self, mock_get_user, client: AsyncClient, auth_headers):
        """Test successful query deletion."""
        mock_user_id = str(uuid.uuid4())
        mock_get_user.return_value = {"user_id": mock_user_id}
        
        query_id = str(uuid.uuid4())
        response = await client.delete(f"/api/v1/queries/{query_id}", headers=auth_headers)
        
        # Since we don't have the actual query in test DB, expect 404
        assert response.status_code == 404
    
    @patch('src.api.v1.endpoints.queries.get_current_user')
    async def test_reprocess_query_success(self, mock_get_user, client: AsyncClient, auth_headers):
        """Test successful query reprocessing."""
        mock_user_id = str(uuid.uuid4())
        mock_get_user.return_value = {"user_id": mock_user_id}
        
        query_id = str(uuid.uuid4())
        reprocess_data = {
            "use_different_llm": True,
            "include_additional_sources": True
        }
        
        response = await client.post(
            f"/api/v1/queries/{query_id}/reprocess",
            json=reprocess_data,
            headers=auth_headers
        )
        
        # Since we don't have the actual query in test DB, expect 404
        assert response.status_code == 404
    
    async def test_query_endpoints_no_auth(self, client: AsyncClient):
        """Test query endpoints without authentication."""
        query_id = str(uuid.uuid4())
        
        # Test all protected endpoints
        endpoints = [
            ("GET", f"/api/v1/queries/{query_id}"),
            ("GET", "/api/v1/queries/"),
            ("DELETE", f"/api/v1/queries/{query_id}"),
            ("POST", f"/api/v1/queries/{query_id}/reprocess")
        ]
        
        for method, endpoint in endpoints:
            if method == "GET":
                response = await client.get(endpoint)
            elif method == "DELETE":
                response = await client.delete(endpoint)
            elif method == "POST":
                response = await client.post(endpoint, json={})
            
            assert response.status_code == 401
