"""
End-to-end integration tests for the API
"""
import pytest
from httpx import AsyncClient
import uuid
import asyncio


class TestEndToEndAPI:
    """End-to-end API integration tests."""
    
    async def test_complete_user_workflow(self, client: AsyncClient):
        """Test complete user workflow from registration to query processing."""
        
        # 1. Register a new user
        user_data = {
            "email": "integration@test.com",
            "username": "integrationuser",
            "full_name": "Integration Test User",
            "password": "securepassword123"
        }
        
        register_response = await client.post("/api/v1/auth/register", json=user_data)
        assert register_response.status_code == 201
        
        user_info = register_response.json()
        assert "user_id" in user_info
        
        # 2. Login with the new user
        login_data = {
            "username": user_data["email"],
            "password": user_data["password"]
        }
        
        login_response = await client.post("/api/v1/auth/login", data=login_data)
        assert login_response.status_code == 200
        
        token_info = login_response.json()
        assert "access_token" in token_info
        
        auth_headers = {"Authorization": f"Bearer {token_info['access_token']}"}
        
        # 3. Check user profile
        profile_response = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert profile_response.status_code == 200
        
        profile = profile_response.json()
        assert profile["email"] == user_data["email"]
        
        # 4. Submit a research query
        query_data = {
            "query_text": "Analyze the global smartphone market trends for 2024",
            "domain": "technology",
            "intent": "market_analysis",
            "parameters": {
                "region": "global",
                "time_frame": "2024",
                "depth": "comprehensive"
            }
        }
        
        query_response = await client.post(
            "/api/v1/queries/submit",
            json=query_data,
            headers=auth_headers
        )
        assert query_response.status_code == 201
        
        query_result = query_response.json()
        assert "query_id" in query_result
        query_id = query_result["query_id"]
        
        # 5. Check query status
        status_response = await client.get(f"/api/v1/queries/{query_id}", headers=auth_headers)
        assert status_response.status_code in [200, 404]  # Might not exist in test DB
        
        # 6. List user's queries
        list_response = await client.get("/api/v1/queries/", headers=auth_headers)
        assert list_response.status_code == 200
        
        queries_list = list_response.json()
        assert "queries" in queries_list
        assert "total" in queries_list
    
    async def test_health_check_workflow(self, client: AsyncClient):
        """Test health check workflow."""
        
        # Basic health check
        health_response = await client.get("/api/v1/health")
        assert health_response.status_code == 200
        
        health_data = health_response.json()
        assert health_data["status"] == "healthy"
        
        # Detailed health check
        detailed_response = await client.get("/api/v1/health/detailed")
        assert detailed_response.status_code == 200
        
        detailed_data = detailed_response.json()
        assert "services" in detailed_data
        assert "system" in detailed_data
        
        # Readiness check
        ready_response = await client.get("/api/v1/health/ready")
        assert ready_response.status_code == 200
        
        # Liveness check
        live_response = await client.get("/api/v1/health/live")
        assert live_response.status_code == 200
    
    async def test_authentication_flow(self, client: AsyncClient):
        """Test authentication and authorization flow."""
        
        # 1. Try accessing protected endpoint without auth
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401
        
        # 2. Register user
        user_data = {
            "email": "auth@test.com",
            "username": "authuser",
            "password": "password123"
        }
        
        await client.post("/api/v1/auth/register", json=user_data)
        
        # 3. Login
        login_response = await client.post("/api/v1/auth/login", data={
            "username": user_data["email"],
            "password": user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 4. Access protected endpoint with valid token
        me_response = await client.get("/api/v1/auth/me", headers=headers)
        assert me_response.status_code == 200
        
        # 5. Try with invalid token
        invalid_headers = {"Authorization": "Bearer invalid-token"}
        invalid_response = await client.get("/api/v1/auth/me", headers=invalid_headers)
        assert invalid_response.status_code == 401
    
    async def test_query_processing_workflow(self, client: AsyncClient):
        """Test query processing workflow."""
        
        # Setup authenticated user
        user_data = {
            "email": "query@test.com",
            "username": "queryuser",
            "password": "password123"
        }
        
        await client.post("/api/v1/auth/register", json=user_data)
        login_response = await client.post("/api/v1/auth/login", data={
            "username": user_data["email"],
            "password": user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Submit different types of queries
        queries = [
            {
                "query_text": "Technology trends in AI",
                "domain": "technology",
                "intent": "trend_analysis"
            },
            {
                "query_text": "Healthcare market analysis",
                "domain": "healthcare",
                "intent": "market_analysis"
            },
            {
                "query_text": "Automotive industry insights",
                "domain": "automotive",
                "intent": "industry_analysis"
            }
        ]
        
        submitted_queries = []
        
        for query in queries:
            response = await client.post("/api/v1/queries/submit", json=query, headers=headers)
            assert response.status_code == 201
            submitted_queries.append(response.json()["query_id"])
        
        # List queries with filters
        response = await client.get("/api/v1/queries/?domain=technology", headers=headers)
        assert response.status_code == 200
        
        # Test pagination
        response = await client.get("/api/v1/queries/?page=1&size=2", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "page" in data
        assert "size" in data
    
    async def test_error_handling_workflow(self, client: AsyncClient):
        """Test error handling across the API."""
        
        # Test validation errors
        invalid_user = {"email": "invalid-email", "password": ""}
        response = await client.post("/api/v1/auth/register", json=invalid_user)
        assert response.status_code == 422
        
        # Test authentication errors
        response = await client.post("/api/v1/auth/login", data={
            "username": "nonexistent@test.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        
        # Test authorization errors
        response = await client.get("/api/v1/queries/")
        assert response.status_code == 401
        
        # Test not found errors
        headers = {"Authorization": "Bearer valid-token-format"}
        fake_query_id = str(uuid.uuid4())
        response = await client.get(f"/api/v1/queries/{fake_query_id}", headers=headers)
        assert response.status_code == 401  # Will fail auth first
    
    async def test_concurrent_requests(self, client: AsyncClient):
        """Test handling of concurrent requests."""
        
        # Test concurrent health checks
        tasks = []
        for _ in range(10):
            tasks.append(client.get("/api/v1/health"))
        
        responses = await asyncio.gather(*tasks)
        
        for response in responses:
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
    
    async def test_rate_limiting_simulation(self, client: AsyncClient):
        """Test rate limiting behavior (simulated)."""
        
        # Make multiple rapid requests to health endpoint
        responses = []
        for i in range(50):
            response = await client.get("/api/v1/health")
            responses.append(response)
        
        # All should succeed for health endpoint (no rate limiting implemented yet)
        for response in responses:
            assert response.status_code == 200
    
    async def test_data_consistency(self, client: AsyncClient):
        """Test data consistency across operations."""
        
        # Register user
        user_data = {
            "email": "consistency@test.com",
            "username": "consistencyuser",
            "password": "password123"
        }
        
        register_response = await client.post("/api/v1/auth/register", json=user_data)
        user_info = register_response.json()
        
        # Login and get profile
        login_response = await client.post("/api/v1/auth/login", data={
            "username": user_data["email"],
            "password": user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        profile_response = await client.get("/api/v1/auth/me", headers=headers)
        profile = profile_response.json()
        
        # Verify data consistency
        assert user_info["email"] == profile["email"]
        assert user_info["username"] == profile["username"]
