# Market Research AI Backend - Kubernetes Deployment

This directory contains Kubernetes manifests for deploying the Market Research AI Backend to a Kubernetes cluster.

## Files Overview

- `namespace.yaml` - Creates the application namespace
- `configmap.yaml` - Application configuration
- `secret.yaml` - Sensitive configuration (API keys, passwords)
- `postgres.yaml` - PostgreSQL database deployment and service
- `redis.yaml` - Redis cache deployment and service
- `api-deployment.yaml` - Main API application deployment
- `api-service.yaml` - API service for external access
- `ingress.yaml` - Ingress configuration for external routing
- `hpa.yaml` - Horizontal Pod Autoscaler for scaling

## Deployment Instructions

1. **Create namespace and configuration:**
   ```bash
   kubectl apply -f namespace.yaml
   kubectl apply -f configmap.yaml
   kubectl apply -f secret.yaml
   ```

2. **Deploy databases:**
   ```bash
   kubectl apply -f postgres.yaml
   kubectl apply -f redis.yaml
   ```

3. **Deploy the API:**
   ```bash
   kubectl apply -f api-deployment.yaml
   kubectl apply -f api-service.yaml
   ```

4. **Configure external access:**
   ```bash
   kubectl apply -f ingress.yaml
   kubectl apply -f hpa.yaml
   ```

## Environment Configuration

Update the `secret.yaml` file with your actual API keys and credentials before deployment.

## Monitoring

The deployment includes:
- Health check endpoints
- Prometheus metrics
- Resource limits and requests
- Horizontal Pod Autoscaling

## Scaling

The HPA will automatically scale the API pods based on CPU and memory usage.
