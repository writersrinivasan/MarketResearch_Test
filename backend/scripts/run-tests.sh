#!/bin/bash

# Test Runner Script for Market Research AI Backend
set -e

echo "🧪 Running Market Research AI Backend tests..."

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "🐍 Activating virtual environment..."
    source venv/bin/activate
fi

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
    echo "❌ pytest is not installed. Installing..."
    pip install pytest pytest-asyncio pytest-cov httpx
fi

# Set test environment variables
export ENVIRONMENT=testing
export DEBUG=false
export DATABASE_URL=sqlite:///./test.db

echo "🏥 Running health checks..."
python -c "
import asyncio
from src.core.config import get_settings

async def test_config():
    settings = get_settings()
    print(f'✅ Configuration loaded: {settings.environment} environment')

asyncio.run(test_config())
"

echo "🧪 Running unit tests..."
pytest tests/api/ tests/services/ -v --tb=short

echo "🔗 Running integration tests..."
pytest tests/integration/ -v --tb=short

echo "📊 Running tests with coverage..."
pytest --cov=src --cov-report=term-missing --cov-report=html:htmlcov tests/

echo ""
echo "🎉 All tests completed!"
echo "📊 Coverage report available in htmlcov/index.html"
echo ""
