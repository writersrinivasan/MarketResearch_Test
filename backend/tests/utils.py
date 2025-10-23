"""
Test utilities and helpers
"""
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from sqlalchemy.orm import Session
from src.models import User, ResearchQuery
from src.core.security import get_password_hash, create_access_token


class TestDataFactory:
    """Factory for creating test data."""
    
    @staticmethod
    def create_test_user(
        db: Session,
        email: str = "test@example.com",
        username: str = "testuser",
        password: str = "testpass123",
        **kwargs
    ) -> User:
        """Create a test user in the database."""
        user_data = {
            "email": email,
            "username": username,
            "hashed_password": get_password_hash(password),
            "full_name": kwargs.get("full_name", "Test User"),
            "is_active": kwargs.get("is_active", True),
            "is_verified": kwargs.get("is_verified", True),
        }
        
        user = User(**user_data)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    
    @staticmethod
    def create_test_query(
        db: Session,
        user_id: str,
        query_text: str = "Test research query",
        domain: str = "technology",
        **kwargs
    ) -> ResearchQuery:
        """Create a test research query in the database."""
        query_data = {
            "user_id": user_id,
            "query_text": query_text,
            "domain": domain,
            "intent": kwargs.get("intent", "analysis"),
            "status": kwargs.get("status", "pending"),
            "parameters": kwargs.get("parameters", {}),
            "priority": kwargs.get("priority", "normal"),
        }
        
        query = ResearchQuery(**query_data)
        db.add(query)
        db.commit()
        db.refresh(query)
        return query
    
    @staticmethod
    def create_auth_token(user_id: str, expires_delta: Optional[timedelta] = None) -> str:
        """Create an authentication token for testing."""
        if expires_delta is None:
            expires_delta = timedelta(hours=1)
        
        return create_access_token(
            data={"sub": str(user_id)},
            expires_delta=expires_delta
        )


class APITestHelper:
    """Helper methods for API testing."""
    
    @staticmethod
    def assert_valid_uuid(uuid_string: str) -> None:
        """Assert that a string is a valid UUID."""
        try:
            uuid.UUID(uuid_string)
        except ValueError:
            raise AssertionError(f"'{uuid_string}' is not a valid UUID")
    
    @staticmethod
    def assert_valid_timestamp(timestamp_string: str) -> None:
        """Assert that a string is a valid ISO timestamp."""
        try:
            datetime.fromisoformat(timestamp_string.replace('Z', '+00:00'))
        except ValueError:
            raise AssertionError(f"'{timestamp_string}' is not a valid ISO timestamp")
    
    @staticmethod
    def assert_response_structure(response_data: Dict[str, Any], expected_keys: list) -> None:
        """Assert that response data contains expected keys."""
        for key in expected_keys:
            assert key in response_data, f"Expected key '{key}' not found in response"
    
    @staticmethod
    def assert_error_response(response_data: Dict[str, Any]) -> None:
        """Assert that response is a properly formatted error response."""
        assert "detail" in response_data or "message" in response_data
    
    @staticmethod
    def create_sample_query_data(
        query_text: str = "Sample research query",
        domain: str = "technology",
        **kwargs
    ) -> Dict[str, Any]:
        """Create sample query data for testing."""
        return {
            "query_text": query_text,
            "domain": domain,
            "intent": kwargs.get("intent", "analysis"),
            "parameters": kwargs.get("parameters", {
                "region": "global",
                "time_frame": "2024"
            })
        }
    
    @staticmethod
    def create_sample_user_data(
        email: str = "test@example.com",
        username: str = "testuser",
        password: str = "testpass123"
    ) -> Dict[str, Any]:
        """Create sample user data for testing."""
        return {
            "email": email,
            "username": username,
            "password": password,
            "full_name": f"Test User {username}"
        }


class MockDataGenerator:
    """Generator for mock data used in tests."""
    
    @staticmethod
    def generate_llm_response(
        query_text: str,
        domain: str = "technology",
        confidence: float = 0.85
    ) -> Dict[str, Any]:
        """Generate a mock LLM response."""
        return {
            "response": f"Mock analysis for: {query_text}",
            "metadata": {
                "model": "mock-model",
                "provider": "mock",
                "confidence": confidence,
                "token_usage": {
                    "prompt_tokens": 100,
                    "completion_tokens": 200,
                    "total_tokens": 300
                },
                "processing_time": 2.5
            }
        }
    
    @staticmethod
    def generate_domain_selection_result(
        domain: str = "technology",
        confidence: float = 0.9
    ) -> Dict[str, Any]:
        """Generate a mock domain selection result."""
        return {
            "domain": domain,
            "confidence": confidence,
            "sub_domains": ["artificial_intelligence", "machine_learning"],
            "reasoning": f"Selected {domain} based on keyword analysis"
        }
    
    @staticmethod
    def generate_data_retrieval_result(
        sources: int = 3
    ) -> Dict[str, Any]:
        """Generate mock data retrieval result."""
        return {
            "sources": [f"Source_{i+1}" for i in range(sources)],
            "data": [
                {
                    "title": f"Article {i+1}",
                    "content": f"Mock content for article {i+1}",
                    "source": f"Source_{i+1}",
                    "relevance_score": 0.8 - (i * 0.1)
                }
                for i in range(sources)
            ],
            "metadata": {
                "total_sources": sources,
                "retrieval_time": 1.2,
                "average_relevance": 0.75
            }
        }


class DatabaseTestHelper:
    """Helper for database operations in tests."""
    
    @staticmethod
    def cleanup_test_data(db: Session) -> None:
        """Clean up test data from database."""
        # Delete in reverse order of dependencies
        db.query(ResearchQuery).delete()
        db.query(User).delete()
        db.commit()
    
    @staticmethod
    def count_records(db: Session, model_class) -> int:
        """Count records in a table."""
        return db.query(model_class).count()
    
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[User]:
        """Get user by email."""
        return db.query(User).filter(User.email == email).first()
    
    @staticmethod
    def get_queries_by_user(db: Session, user_id: str) -> list:
        """Get all queries for a user."""
        return db.query(ResearchQuery).filter(ResearchQuery.user_id == user_id).all()


def load_test_config() -> Dict[str, Any]:
    """Load test configuration."""
    return {
        "database_url": "sqlite:///./test.db",
        "secret_key": "test-secret-key-for-jwt-tokens",
        "algorithm": "HS256",
        "access_token_expire_minutes": 30,
        "test_mode": True
    }


def assert_query_processing_result(result: Dict[str, Any]) -> None:
    """Assert that query processing result has expected structure."""
    required_keys = ["status", "result", "metadata"]
    for key in required_keys:
        assert key in result, f"Missing required key: {key}"
    
    assert result["status"] in ["pending", "processing", "completed", "failed"]
    
    if result["status"] == "completed":
        assert "summary" in result["result"] or "response" in result["result"]
