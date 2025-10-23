"""
Shared test configuration and fixtures
"""
import pytest
import asyncio
from typing import Generator, AsyncGenerator
from httpx import AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.main import app
from src.core.database import Base, get_db
from src.core.cache import get_redis
from src.core.config import settings


# Test database setup
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def test_db():
    """Create a fresh database for each test."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(test_db):
    """Create a database session for testing."""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def override_get_db(db_session):
    """Override the get_db dependency."""
    def _get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = _get_db
    yield
    app.dependency_overrides.clear()


class MockRedis:
    """Mock Redis client for testing."""
    
    def __init__(self):
        self.data = {}
    
    async def get(self, key: str):
        return self.data.get(key)
    
    async def set(self, key: str, value: str, ex: int = None):
        self.data[key] = value
    
    async def delete(self, key: str):
        self.data.pop(key, None)
    
    async def exists(self, key: str):
        return key in self.data
    
    async def close(self):
        pass


@pytest.fixture(scope="function")
def mock_redis():
    """Mock Redis for testing."""
    redis_mock = MockRedis()
    
    async def get_mock_redis():
        return redis_mock
    
    app.dependency_overrides[get_redis] = get_mock_redis
    yield redis_mock
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
async def client(override_get_db, mock_redis) -> AsyncGenerator[AsyncClient, None]:
    """Create an async HTTP client for testing."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture(scope="function")
def sample_user_data():
    """Sample user data for testing."""
    return {
        "email": "test@example.com",
        "username": "testuser",
        "full_name": "Test User",
        "password": "testpassword123"
    }


@pytest.fixture(scope="function")
def sample_query_data():
    """Sample research query data for testing."""
    return {
        "query_text": "What are the latest trends in electric vehicle adoption in Europe?",
        "domain": "automotive",
        "intent": "trend_analysis",
        "parameters": {
            "region": "Europe",
            "time_frame": "2024",
            "depth": "comprehensive"
        }
    }


@pytest.fixture(scope="function")
def auth_headers():
    """Authentication headers for testing."""
    # This would typically include a valid JWT token
    # For testing, we'll create a mock token
    return {"Authorization": "Bearer test-token"}
