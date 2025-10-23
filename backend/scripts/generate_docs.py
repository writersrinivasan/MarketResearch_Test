"""
API Documentation Generator
Generates comprehensive API documentation with examples
"""
from typing import Dict, Any, List
import json
from pathlib import Path

from src.main import app


def generate_api_documentation():
    """Generate comprehensive API documentation."""
    
    # Get OpenAPI schema
    openapi_schema = app.openapi()
    
    # Enhance the schema with better descriptions and examples
    enhanced_schema = enhance_openapi_schema(openapi_schema)
    
    # Generate documentation files
    generate_markdown_docs(enhanced_schema)
    generate_postman_collection(enhanced_schema)
    generate_openapi_json(enhanced_schema)
    
    print("✅ API documentation generated successfully!")
    print("📄 Files generated:")
    print("  - docs/api/README.md (Markdown documentation)")
    print("  - docs/api/openapi.json (OpenAPI specification)")
    print("  - docs/api/postman_collection.json (Postman collection)")


def enhance_openapi_schema(schema: Dict[str, Any]) -> Dict[str, Any]:
    """Enhance OpenAPI schema with better descriptions and examples."""
    
    # Update info section
    schema["info"].update({
        "title": "Market Research AI Backend API",
        "description": """
# Market Research AI Backend API

A comprehensive API for AI-driven market research and analysis.

## Features

- **Multi-LLM Integration**: OpenAI, Anthropic, Google, Perplexity
- **Real-time Data**: Market data, news, social trends
- **Domain Intelligence**: Automatic domain classification and routing
- **Scalable Architecture**: Cloud-native with Kubernetes support

## Authentication

The API uses JWT Bearer tokens for authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

## Rate Limiting

- 100 requests per minute per user
- Burst limit: 200 requests
- Rate limit headers included in responses

## Response Format

All responses follow a consistent format:

```json
{
    "status": "success|error",
    "data": {...},
    "message": "Human readable message",
    "timestamp": "2024-01-01T00:00:00Z"
}
```
        """,
        "version": "1.0.0",
        "contact": {
            "name": "Market Research AI Team",
            "email": "support@marketresearch.ai"
        },
        "license": {
            "name": "MIT License",
            "url": "https://opensource.org/licenses/MIT"
        }
    })
    
    # Add servers
    schema["servers"] = [
        {
            "url": "https://api.marketresearch.ai",
            "description": "Production server"
        },
        {
            "url": "https://staging-api.marketresearch.ai",
            "description": "Staging server"
        },
        {
            "url": "http://localhost:8000",
            "description": "Development server"
        }
    ]
    
    # Enhance path descriptions with examples
    enhance_path_descriptions(schema)
    
    return schema


def enhance_path_descriptions(schema: Dict[str, Any]):
    """Enhance path descriptions with detailed examples."""
    
    paths = schema.get("paths", {})
    
    # Health endpoints
    if "/api/v1/health" in paths:
        paths["/api/v1/health"]["get"]["summary"] = "Basic health check"
        paths["/api/v1/health"]["get"]["description"] = """
Returns basic health status of the API service.

This endpoint is used for:
- Load balancer health checks
- Monitoring systems
- Service discovery
        """
    
    # Authentication endpoints
    if "/api/v1/auth/register" in paths:
        paths["/api/v1/auth/register"]["post"]["summary"] = "Register new user"
        paths["/api/v1/auth/register"]["post"]["description"] = """
Register a new user account.

**Requirements:**
- Unique email address
- Unique username (3-50 characters)
- Strong password (8+ characters)

**Response includes:**
- User ID
- Registration timestamp
- Account verification status
        """
    
    if "/api/v1/auth/login" in paths:
        paths["/api/v1/auth/login"]["post"]["summary"] = "User login"
        paths["/api/v1/auth/login"]["post"]["description"] = """
Authenticate user and receive JWT token.

**Login Methods:**
- Email + Password
- Username + Password

**Response includes:**
- JWT access token
- Token expiration time
- User profile summary
        """
    
    # Query endpoints
    if "/api/v1/queries/submit" in paths:
        paths["/api/v1/queries/submit"]["post"]["summary"] = "Submit research query"
        paths["/api/v1/queries/submit"]["post"]["description"] = """
Submit a new market research query for AI analysis.

**Processing Pipeline:**
1. Domain classification
2. Data retrieval from multiple sources
3. LLM analysis and synthesis
4. Response formatting

**Query Types:**
- Market analysis
- Trend research
- Competitive intelligence
- Industry insights

**Response Time:**
- Simple queries: 10-30 seconds
- Complex queries: 30-90 seconds
        """


def generate_markdown_docs(schema: Dict[str, Any]):
    """Generate Markdown documentation."""
    
    docs_dir = Path("docs/api")
    docs_dir.mkdir(parents=True, exist_ok=True)
    
    markdown_content = f"""
# Market Research AI Backend API Documentation

{schema['info']['description']}

## Base URL

```
{schema['servers'][0]['url']}
```

## Authentication

All API endpoints (except health checks) require authentication using JWT Bearer tokens.

### Get Access Token

```bash
curl -X POST \\
  {schema['servers'][0]['url']}/api/v1/auth/login \\
  -H 'Content-Type: application/x-www-form-urlencoded' \\
  -d 'username=your@email.com&password=yourpassword'
```

### Use Token

```bash
curl -X GET \\
  {schema['servers'][0]['url']}/api/v1/queries/ \\
  -H 'Authorization: Bearer YOUR_JWT_TOKEN'
```

## Endpoints

"""
    
    # Add endpoint documentation
    paths = schema.get("paths", {})
    for path, methods in paths.items():
        markdown_content += f"### {path}\n\n"
        
        for method, details in methods.items():
            if method in ["get", "post", "put", "delete"]:
                markdown_content += f"#### {method.upper()}\n\n"
                markdown_content += f"**Summary:** {details.get('summary', 'No summary')}\n\n"
                
                if 'description' in details:
                    markdown_content += f"{details['description']}\n\n"
                
                # Add example request
                markdown_content += generate_curl_example(path, method.upper(), schema['servers'][0]['url'])
                
                markdown_content += "\n---\n\n"
    
    # Write to file
    with open(docs_dir / "README.md", "w") as f:
        f.write(markdown_content)


def generate_curl_example(path: str, method: str, base_url: str) -> str:
    """Generate curl example for endpoint."""
    
    curl_cmd = f"```bash\ncurl -X {method}"
    
    if method in ["POST", "PUT"]:
        curl_cmd += " \\\n  -H 'Content-Type: application/json'"
        
        if "auth" not in path and "health" not in path:
            curl_cmd += " \\\n  -H 'Authorization: Bearer YOUR_JWT_TOKEN'"
        
        # Add sample data for specific endpoints
        if "register" in path:
            sample_data = {
                "email": "user@example.com",
                "username": "newuser",
                "password": "securepassword123",
                "full_name": "New User"
            }
            curl_cmd += f" \\\n  -d '{json.dumps(sample_data, indent=2)}'"
            
        elif "submit" in path:
            sample_data = {
                "query_text": "What are the latest trends in electric vehicle adoption?",
                "domain": "automotive",
                "intent": "trend_analysis",
                "parameters": {
                    "region": "global",
                    "time_frame": "2024"
                }
            }
            curl_cmd += f" \\\n  -d '{json.dumps(sample_data, indent=2)}'"
    else:
        if "auth" not in path and "health" not in path:
            curl_cmd += " \\\n  -H 'Authorization: Bearer YOUR_JWT_TOKEN'"
    
    curl_cmd += f" \\\n  {base_url}{path}\n```\n"
    
    return curl_cmd


def generate_postman_collection(schema: Dict[str, Any]):
    """Generate Postman collection."""
    
    collection = {
        "info": {
            "name": "Market Research AI Backend API",
            "description": schema["info"]["description"],
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
        },
        "auth": {
            "type": "bearer",
            "bearer": [
                {
                    "key": "token",
                    "value": "{{jwt_token}}",
                    "type": "string"
                }
            ]
        },
        "variable": [
            {
                "key": "baseUrl",
                "value": "http://localhost:8000",
                "type": "string"
            },
            {
                "key": "jwt_token",
                "value": "",
                "type": "string"
            }
        ],
        "item": []
    }
    
    # Add folders for different endpoint groups
    auth_folder = {
        "name": "Authentication",
        "item": []
    }
    
    queries_folder = {
        "name": "Research Queries",
        "item": []
    }
    
    health_folder = {
        "name": "Health Checks",
        "item": []
    }
    
    # Process paths and add to appropriate folders
    paths = schema.get("paths", {})
    for path, methods in paths.items():
        for method, details in methods.items():
            if method in ["get", "post", "put", "delete"]:
                request_item = create_postman_request(path, method, details)
                
                if "/auth/" in path:
                    auth_folder["item"].append(request_item)
                elif "/queries/" in path:
                    queries_folder["item"].append(request_item)
                elif "/health" in path:
                    health_folder["item"].append(request_item)
    
    collection["item"] = [health_folder, auth_folder, queries_folder]
    
    # Write to file
    docs_dir = Path("docs/api")
    docs_dir.mkdir(parents=True, exist_ok=True)
    
    with open(docs_dir / "postman_collection.json", "w") as f:
        json.dump(collection, f, indent=2)


def create_postman_request(path: str, method: str, details: Dict[str, Any]) -> Dict[str, Any]:
    """Create Postman request item."""
    
    request_item = {
        "name": details.get("summary", f"{method.upper()} {path}"),
        "request": {
            "method": method.upper(),
            "header": [],
            "url": {
                "raw": "{{baseUrl}}" + path,
                "host": ["{{baseUrl}}"],
                "path": path.strip("/").split("/")
            }
        }
    }
    
    # Add auth header for protected endpoints
    if "/auth/" not in path and "/health" not in path:
        request_item["request"]["auth"] = {
            "type": "bearer",
            "bearer": [
                {
                    "key": "token",
                    "value": "{{jwt_token}}",
                    "type": "string"
                }
            ]
        }
    
    # Add request body for POST/PUT requests
    if method.upper() in ["POST", "PUT"]:
        if "register" in path:
            request_item["request"]["body"] = {
                "mode": "raw",
                "raw": json.dumps({
                    "email": "user@example.com",
                    "username": "newuser",
                    "password": "securepassword123",
                    "full_name": "New User"
                }, indent=2),
                "options": {
                    "raw": {
                        "language": "json"
                    }
                }
            }
        elif "login" in path:
            request_item["request"]["body"] = {
                "mode": "urlencoded",
                "urlencoded": [
                    {
                        "key": "username",
                        "value": "user@example.com",
                        "type": "text"
                    },
                    {
                        "key": "password",
                        "value": "securepassword123",
                        "type": "text"
                    }
                ]
            }
        elif "submit" in path:
            request_item["request"]["body"] = {
                "mode": "raw",
                "raw": json.dumps({
                    "query_text": "What are the latest trends in electric vehicle adoption?",
                    "domain": "automotive",
                    "intent": "trend_analysis",
                    "parameters": {
                        "region": "global",
                        "time_frame": "2024"
                    }
                }, indent=2),
                "options": {
                    "raw": {
                        "language": "json"
                    }
                }
            }
    
    return request_item


def generate_openapi_json(schema: Dict[str, Any]):
    """Generate OpenAPI JSON specification."""
    
    docs_dir = Path("docs/api")
    docs_dir.mkdir(parents=True, exist_ok=True)
    
    with open(docs_dir / "openapi.json", "w") as f:
        json.dump(schema, f, indent=2)


if __name__ == "__main__":
    generate_api_documentation()
