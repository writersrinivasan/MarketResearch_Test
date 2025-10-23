# Security, Compliance, and Deployment Architecture

## Security Framework

### Authentication and Authorization
```yaml
authentication:
  primary: OAuth 2.0 + OpenID Connect
  providers: 
    - Enterprise SSO (SAML)
    - Google Workspace
    - Microsoft Azure AD
    - Auth0 (fallback)
  
  token_management:
    access_tokens: JWT with 15-minute expiry
    refresh_tokens: Secure httpOnly cookies, 7-day expiry
    api_keys: For programmatic access with scope limitations
    
authorization:
  model: Role-Based Access Control (RBAC) + Attribute-Based (ABAC)
  roles:
    - admin: Full system access
    - analyst: Query access, export capabilities
    - viewer: Read-only access to reports
    - api_user: Programmatic access with rate limits
  
  permissions:
    - query.create
    - query.read
    - data.export
    - admin.manage_users
    - admin.view_analytics
```

### Data Encryption and Privacy
```python
# Encryption Configuration
class SecurityConfig:
    ENCRYPTION_SETTINGS = {
        "data_at_rest": {
            "algorithm": "AES-256-GCM",
            "key_management": "AWS KMS / Google Cloud KMS",
            "database_encryption": "Transparent Data Encryption (TDE)",
            "file_storage": "Server-side encryption (SSE-S3/GCS)"
        },
        "data_in_transit": {
            "tls_version": "TLS 1.3",
            "certificate_management": "Let's Encrypt + AWS Certificate Manager",
            "internal_communication": "mTLS between services",
            "api_security": "HTTPS only with HSTS"
        },
        "sensitive_data_handling": {
            "pii_detection": "Automated PII scanning",
            "data_masking": "Dynamic masking for non-prod environments", 
            "tokenization": "Format-preserving encryption for identifiers",
            "retention_policies": "Automatic data purging per compliance"
        }
    }

# PII Detection and Masking
class DataPrivacyManager:
    def __init__(self):
        self.pii_patterns = {
            "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
            "phone": r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
            "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
            "credit_card": r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b"
        }
    
    def scan_and_mask_pii(self, text: str, mask_char: str = "*") -> tuple:
        """Scan for PII and return masked text with detection report"""
        detected_pii = []
        masked_text = text
        
        for pii_type, pattern in self.pii_patterns.items():
            matches = re.findall(pattern, text)
            if matches:
                detected_pii.append({
                    "type": pii_type,
                    "count": len(matches),
                    "masked": True
                })
                masked_text = re.sub(pattern, mask_char * 8, masked_text)
        
        return masked_text, detected_pii
```

### Compliance Framework

#### GDPR Compliance (EU)
```python
class GDPRCompliance:
    def __init__(self):
        self.lawful_bases = {
            "consent": "User explicit consent for processing",
            "contract": "Processing necessary for contract performance", 
            "legal_obligation": "Processing required by law",
            "legitimate_interests": "Legitimate business interests"
        }
    
    def handle_data_subject_request(self, request_type: str, user_id: str):
        """Handle GDPR data subject rights requests"""
        
        if request_type == "access":
            return self.export_user_data(user_id)
        elif request_type == "rectification":
            return self.update_user_data(user_id) 
        elif request_type == "erasure":
            return self.delete_user_data(user_id)
        elif request_type == "portability":
            return self.export_portable_data(user_id)
        elif request_type == "objection":
            return self.stop_processing(user_id)
    
    def data_retention_policy(self):
        """Implement automatic data deletion per GDPR requirements"""
        retention_periods = {
            "query_logs": "2 years",
            "user_profiles": "Account lifetime + 30 days",
            "analytics_data": "3 years (anonymized)",
            "audit_logs": "7 years (compliance requirement)"
        }
        return retention_periods
```

#### HIPAA Compliance (Healthcare Data)
```python
class HIPAACompliance:
    def __init__(self):
        self.phi_safeguards = {
            "administrative": [
                "Access management procedures",
                "Workforce training programs", 
                "Incident response procedures",
                "Business associate agreements"
            ],
            "physical": [
                "Facility access controls",
                "Device and media controls",
                "Workstation security"
            ],
            "technical": [
                "Access control systems",
                "Audit logging",
                "Data integrity controls",
                "Transmission security"
            ]
        }
    
    def assess_phi_risk(self, query_content: str) -> dict:
        """Assess if query contains Protected Health Information"""
        phi_indicators = [
            "patient", "diagnosis", "treatment", "medical record",
            "health condition", "prescription", "doctor visit"
        ]
        
        risk_level = "low"
        detected_indicators = []
        
        for indicator in phi_indicators:
            if indicator.lower() in query_content.lower():
                detected_indicators.append(indicator)
                risk_level = "high"
        
        return {
            "risk_level": risk_level,
            "phi_indicators": detected_indicators,
            "compliance_actions": self._get_compliance_actions(risk_level)
        }
```

### Audit Trail and Monitoring
```python
class AuditManager:
    def __init__(self):
        self.audit_events = {
            "user_authentication": ["login", "logout", "failed_login"],
            "data_access": ["query_submitted", "data_retrieved", "report_exported"],
            "admin_actions": ["user_created", "permissions_modified", "system_config_changed"],
            "security_events": ["suspicious_activity", "data_breach_detected", "unauthorized_access"]
        }
    
    def log_event(self, event_type: str, user_id: str, details: dict):
        """Log audit events with full context"""
        audit_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "user_id": user_id,
            "session_id": details.get("session_id"),
            "ip_address": details.get("ip_address"),
            "user_agent": details.get("user_agent"),
            "resource_accessed": details.get("resource"),
            "outcome": details.get("outcome", "success"),
            "additional_context": details.get("context", {}),
            "compliance_flags": self._check_compliance_requirements(event_type)
        }
        
        # Store in tamper-proof audit log
        self.store_audit_record(audit_record)
        
        # Real-time alerting for critical events
        if event_type in ["data_breach_detected", "unauthorized_access"]:
            self.send_security_alert(audit_record)
```

---

## Deployment Architecture

### Infrastructure as Code (IaC)
```yaml
# Terraform Configuration for AWS Deployment
infrastructure:
  provider: AWS (multi-region deployment)
  regions: 
    primary: us-east-1
    secondary: us-west-2
    compliance: eu-west-1 (GDPR)

  compute:
    kubernetes_cluster: EKS with managed node groups
    instance_types:
      - api_services: t3.large (2 vCPU, 8GB RAM)
      - llm_services: c5.2xlarge (8 vCPU, 16GB RAM) 
      - data_processing: r5.xlarge (4 vCPU, 32GB RAM)
      - gpu_workloads: p3.2xlarge (GPU for embeddings)

  storage:
    database: RDS PostgreSQL Multi-AZ
    vector_db: Pinecone (managed) / Self-hosted Weaviate
    cache: ElastiCache Redis Cluster
    file_storage: S3 with Cross-Region Replication

  networking:
    vpc: Multi-AZ VPC with private subnets
    load_balancer: Application Load Balancer with WAF
    cdn: CloudFront for static assets and API caching
    dns: Route 53 with health checks and failover

  security:
    secrets: AWS Secrets Manager
    encryption: AWS KMS with CMK
    monitoring: CloudWatch + Prometheus + Grafana
    logging: ELK Stack (Elasticsearch, Logstash, Kibana)
```

### Kubernetes Deployment Manifests
```yaml
# API Gateway Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-gateway
  labels:
    app: api-gateway
spec:
  replicas: 3
  selector:
    matchLabels:
      app: api-gateway
  template:
    metadata:
      labels:
        app: api-gateway
    spec:
      containers:
      - name: api-gateway
        image: market-research/api-gateway:latest
        ports:
        - containerPort: 8080
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: url
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi" 
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 5

---
# Query Orchestrator Service
apiVersion: apps/v1
kind: Deployment
metadata:
  name: query-orchestrator
spec:
  replicas: 5
  selector:
    matchLabels:
      app: query-orchestrator
  template:
    spec:
      containers:
      - name: query-orchestrator
        image: market-research/query-orchestrator:latest
        env:
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: redis-credentials
              key: url
        - name: KAFKA_BROKERS
          value: "kafka-cluster:9092"
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"

---
# LLM Integrator Service (High Memory)
apiVersion: apps/v1  
kind: Deployment
metadata:
  name: llm-integrator
spec:
  replicas: 3
  selector:
    matchLabels:
      app: llm-integrator
  template:
    spec:
      containers:
      - name: llm-integrator
        image: market-research/llm-integrator:latest
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: llm-api-keys
              key: openai
        - name: ANTHROPIC_API_KEY
          valueFrom:
            secretKeyRef:
              name: llm-api-keys
              key: anthropic
        resources:
          requests:
            memory: "4Gi"
            cpu: "2000m"
          limits:
            memory: "8Gi"
            cpu: "4000m"
```

### Auto-scaling Configuration
```yaml
# Horizontal Pod Autoscaler
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: query-orchestrator-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: query-orchestrator
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  - type: Pods
    pods:
      metric:
        name: kafka_consumer_lag
      target:
        type: AverageValue
        averageValue: "100"

---
# Vertical Pod Autoscaler for Memory Optimization
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: llm-integrator-vpa
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: llm-integrator
  updatePolicy:
    updateMode: "Auto"
  resourcePolicy:
    containerPolicies:
    - containerName: llm-integrator
      minAllowed:
        cpu: 1000m
        memory: 2Gi
      maxAllowed:
        cpu: 8000m
        memory: 16Gi
```

### CI/CD Pipeline
```yaml
# GitHub Actions Workflow
name: Deploy Market Research Backend

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-asyncio pytest-cov
    - name: Run tests
      run: |
        pytest tests/ --cov=src/ --cov-report=xml
    - name: Upload coverage
      uses: codecov/codecov-action@v3

  security-scan:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Security scan
      run: |
        pip install bandit safety
        bandit -r src/
        safety check -r requirements.txt

  build-and-deploy:
    needs: [test, security-scan]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
    - uses: actions/checkout@v3
    
    - name: Configure AWS credentials
      uses: aws-actions/configure-aws-credentials@v2
      with:
        aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
        aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
        aws-region: us-east-1

    - name: Build and push Docker images
      run: |
        # Build all service images
        docker build -t $ECR_REGISTRY/query-orchestrator:$GITHUB_SHA ./services/query-orchestrator/
        docker build -t $ECR_REGISTRY/llm-integrator:$GITHUB_SHA ./services/llm-integrator/
        docker build -t $ECR_REGISTRY/data-retriever:$GITHUB_SHA ./services/data-retriever/
        
        # Push to ECR
        aws ecr get-login-password | docker login --username AWS --password-stdin $ECR_REGISTRY
        docker push $ECR_REGISTRY/query-orchestrator:$GITHUB_SHA
        docker push $ECR_REGISTRY/llm-integrator:$GITHUB_SHA
        docker push $ECR_REGISTRY/data-retriever:$GITHUB_SHA

    - name: Deploy to EKS
      run: |
        aws eks update-kubeconfig --name market-research-cluster
        helm upgrade --install market-research-backend ./helm-charts/ \
          --set image.tag=$GITHUB_SHA \
          --set environment=production
```

### Monitoring and Observability
```python
# Observability Configuration
class ObservabilityConfig:
    METRICS = {
        "application_metrics": {
            "query_processing_time": "histogram",
            "llm_response_time": "histogram", 
            "cache_hit_rate": "gauge",
            "error_rate": "counter",
            "concurrent_users": "gauge"
        },
        "business_metrics": {
            "queries_per_domain": "counter",
            "revenue_per_query": "histogram",
            "user_satisfaction_score": "gauge",
            "feature_usage": "counter"
        },
        "infrastructure_metrics": {
            "cpu_usage": "gauge",
            "memory_usage": "gauge",
            "network_io": "counter",
            "disk_usage": "gauge"
        }
    }
    
    ALERTING_RULES = {
        "critical": {
            "error_rate > 5%": "immediate",
            "response_time > 10s": "immediate", 
            "service_down": "immediate"
        },
        "warning": {
            "error_rate > 2%": "5 minutes",
            "response_time > 5s": "5 minutes",
            "memory_usage > 80%": "5 minutes"
        }
    }

# Structured Logging
import structlog
import json

logger = structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

# Usage in services
async def process_query(query: str, user_id: str):
    logger = structlog.get_logger()
    
    logger.info(
        "Query processing started",
        query_id=generate_query_id(),
        user_id=user_id,
        query_length=len(query),
        timestamp=datetime.utcnow().isoformat()
    )
    
    try:
        result = await orchestrator.process(query)
        
        logger.info(
            "Query processing completed",
            processing_time=result.processing_time,
            tokens_used=result.tokens_used,
            sources_consulted=len(result.sources),
            confidence_score=result.confidence
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "Query processing failed",
            error=str(e),
            error_type=type(e).__name__,
            traceback=traceback.format_exc()
        )
        raise
```

---

Let me create the final section covering future extensions and implementation roadmap.
