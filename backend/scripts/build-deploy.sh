#!/bin/bash

# Build and Deploy Script for Market Research AI Backend
set -e

# Configuration
IMAGE_NAME="market-research-ai"
TAG=${1:-latest}
REGISTRY=${REGISTRY:-"your-registry.com"}

echo "🚀 Building and deploying Market Research AI Backend..."
echo "🏷️ Image: $IMAGE_NAME:$TAG"

# Build Docker image
echo "🐳 Building Docker image..."
docker build -f docker/Dockerfile -t $IMAGE_NAME:$TAG .

# Tag for registry if specified
if [ "$REGISTRY" != "your-registry.com" ]; then
    echo "🏷️ Tagging image for registry..."
    docker tag $IMAGE_NAME:$TAG $REGISTRY/$IMAGE_NAME:$TAG
fi

# Test the built image
echo "🧪 Testing Docker image..."
docker run --rm --name test-container -d -p 8001:8000 $IMAGE_NAME:$TAG

# Wait for container to start
sleep 10

# Health check
echo "🏥 Running health check..."
if curl -f http://localhost:8001/api/v1/health >/dev/null 2>&1; then
    echo "✅ Health check passed"
else
    echo "❌ Health check failed"
    docker logs test-container
    docker stop test-container
    exit 1
fi

# Stop test container
docker stop test-container

echo "✅ Image build and test successful!"

# Push to registry if specified
if [ "$REGISTRY" != "your-registry.com" ]; then
    echo "📤 Pushing to registry..."
    docker push $REGISTRY/$IMAGE_NAME:$TAG
    echo "✅ Image pushed to registry"
fi

# Deploy to Kubernetes if kubectl is available
if command -v kubectl &> /dev/null; then
    echo "☸️ Deploying to Kubernetes..."
    
    # Update image in deployment
    kubectl set image deployment/api-deployment api=$REGISTRY/$IMAGE_NAME:$TAG -n market-research-ai
    
    # Wait for rollout
    kubectl rollout status deployment/api-deployment -n market-research-ai
    
    echo "✅ Kubernetes deployment updated"
else
    echo "⚠️ kubectl not found, skipping Kubernetes deployment"
fi

echo ""
echo "🎉 Build and deploy complete!"
echo "🏷️ Image: $IMAGE_NAME:$TAG"
echo ""
