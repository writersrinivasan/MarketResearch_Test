#!/bin/bash

# Development Setup Script for Market Research AI Backend
set -e

echo "🚀 Setting up Market Research AI Backend development environment..."

# Check if Python 3.9+ is available
echo "📋 Checking Python version..."
python_version=$(python3 --version 2>&1 | cut -d' ' -f2)
echo "Found Python $python_version"

# Check if Docker is installed and running
echo "📋 Checking Docker..."
if ! docker --version >/dev/null 2>&1; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! docker ps >/dev/null 2>&1; then
    echo "❌ Docker daemon is not running. Please start Docker."
    exit 1
fi
echo "✅ Docker is available"

# Check if Docker Compose is available
echo "📋 Checking Docker Compose..."
if ! docker compose version >/dev/null 2>&1; then
    echo "❌ Docker Compose is not available. Please install Docker Compose."
    exit 1
fi
echo "✅ Docker Compose is available"

# Create Python virtual environment
echo "🐍 Creating Python virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "📁 Virtual environment already exists"
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

# Copy environment file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📄 Creating .env file from template..."
    cp .env.example .env
    echo "✅ .env file created. Please update it with your API keys."
else
    echo "📁 .env file already exists"
fi

# Start services with Docker Compose
echo "🐳 Starting PostgreSQL and Redis services..."
docker compose up -d postgres redis

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check if services are healthy
echo "🏥 Checking service health..."
if docker compose ps | grep -q "Up (healthy)"; then
    echo "✅ Services are healthy"
else
    echo "⚠️ Services may still be starting up. Run 'docker compose ps' to check status."
fi

# Run database migrations (when Alembic is set up)
echo "🗄️ Database setup..."
echo "📝 Note: Run database migrations manually when needed:"
echo "   alembic upgrade head"

echo ""
echo "🎉 Development environment setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Update .env file with your API keys"
echo "2. Run the development server: python -m uvicorn src.main:app --reload"
echo "3. Visit http://localhost:8000/docs for API documentation"
echo "4. Run tests: pytest"
echo ""
echo "🔧 Useful commands:"
echo "   docker compose ps                    # Check service status"
echo "   docker compose logs -f postgres     # View PostgreSQL logs"
echo "   docker compose logs -f redis        # View Redis logs"
echo "   docker compose down                 # Stop services"
echo ""
