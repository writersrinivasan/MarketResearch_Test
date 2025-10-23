"""
Tests for authentication endpoints
"""
import pytest
from httpx import AsyncClient
from unittest.mock import patch


class TestAuthEndpoints:
    """Test authentication endpoints."""
    
    async def test_register_user_success(self, client: AsyncClient, sample_user_data):
        """Test successful user registration."""
        response = await client.post("/api/v1/auth/register", json=sample_user_data)
        assert response.status_code == 201
        
        data = response.json()
        assert "user_id" in data
        assert "email" in data
        assert data["email"] == sample_user_data["email"]
        assert "username" in data
        assert data["username"] == sample_user_data["username"]
        assert "password" not in data  # Password should not be returned
    
    async def test_register_user_duplicate_email(self, client: AsyncClient, sample_user_data):
        """Test registration with duplicate email."""
        # Register user first time
        await client.post("/api/v1/auth/register", json=sample_user_data)
        
        # Try to register with same email
        duplicate_data = sample_user_data.copy()
        duplicate_data["username"] = "different_username"
        
        response = await client.post("/api/v1/auth/register", json=duplicate_data)
        assert response.status_code == 400
        
        data = response.json()
        assert "detail" in data
        assert "email" in data["detail"].lower()
    
    async def test_register_user_duplicate_username(self, client: AsyncClient, sample_user_data):
        """Test registration with duplicate username."""
        # Register user first time
        await client.post("/api/v1/auth/register", json=sample_user_data)
        
        # Try to register with same username
        duplicate_data = sample_user_data.copy()
        duplicate_data["email"] = "different@example.com"
        
        response = await client.post("/api/v1/auth/register", json=duplicate_data)
        assert response.status_code == 400
        
        data = response.json()
        assert "detail" in data
        assert "username" in data["detail"].lower()
    
    async def test_register_user_invalid_data(self, client: AsyncClient):
        """Test registration with invalid data."""
        invalid_data = {
            "email": "invalid-email",  # Invalid email format
            "username": "",  # Empty username
            "password": "123"  # Too short password
        }
        
        response = await client.post("/api/v1/auth/register", json=invalid_data)
        assert response.status_code == 422  # Validation error
    
    async def test_login_success(self, client: AsyncClient, sample_user_data):
        """Test successful login."""
        # Register user first
        await client.post("/api/v1/auth/register", json=sample_user_data)
        
        # Login
        login_data = {
            "username": sample_user_data["email"],
            "password": sample_user_data["password"]
        }
        
        response = await client.post("/api/v1/auth/login", data=login_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
    
    async def test_login_invalid_credentials(self, client: AsyncClient, sample_user_data):
        """Test login with invalid credentials."""
        # Register user first
        await client.post("/api/v1/auth/register", json=sample_user_data)
        
        # Try to login with wrong password
        login_data = {
            "username": sample_user_data["email"],
            "password": "wrongpassword"
        }
        
        response = await client.post("/api/v1/auth/login", data=login_data)
        assert response.status_code == 401
        
        data = response.json()
        assert "detail" in data
    
    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Test login with non-existent user."""
        login_data = {
            "username": "nonexistent@example.com",
            "password": "somepassword"
        }
        
        response = await client.post("/api/v1/auth/login", data=login_data)
        assert response.status_code == 401
    
    @patch('src.api.v1.endpoints.auth.verify_token')
    async def test_get_current_user(self, mock_verify_token, client: AsyncClient, auth_headers):
        """Test getting current user information."""
        # Mock the token verification
        mock_verify_token.return_value = {
            "sub": "test-user-id",
            "username": "testuser"
        }
        
        response = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "user_id" in data
        assert "username" in data
        assert "email" in data
    
    async def test_get_current_user_invalid_token(self, client: AsyncClient):
        """Test getting current user with invalid token."""
        headers = {"Authorization": "Bearer invalid-token"}
        
        response = await client.get("/api/v1/auth/me", headers=headers)
        assert response.status_code == 401
    
    async def test_get_current_user_no_token(self, client: AsyncClient):
        """Test getting current user without token."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401
    
    async def test_refresh_token(self, client: AsyncClient, sample_user_data):
        """Test token refresh functionality."""
        # Register and login user
        await client.post("/api/v1/auth/register", json=sample_user_data)
        
        login_data = {
            "username": sample_user_data["email"],
            "password": sample_user_data["password"]
        }
        
        login_response = await client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Refresh token
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.post("/api/v1/auth/refresh", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
