---
version: "1.1.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Expanded Versioning and Error Handling sections with detailed documentation"
author: "Estate Manager Team"
approval_status: "Approved"
related_standards:
  - "docs/standards/SECURITY_STANDARDS.md"
  - "docs/standards/CODING_STANDARDS.md"
  - "docs/architecture/adr/0004-jwt-rbac-auth.md"
---

# API Standards

## Overview

This document defines the API standards for the Estate Manager platform. All API endpoints must follow these standards to ensure consistency, security, and maintainability.

## Versioning

### URL Versioning

All API endpoints use URL versioning with the format `/api/v{version}/`.

```
GET /api/v1/members
POST /api/v1/payments
GET /api/v1/reports/monthly
```

### Versioning Strategy

The Estate Manager API uses **URL path versioning** (e.g., `/api/v1/`) as the primary versioning strategy. This approach was chosen for the following reasons:

- **Explicit and discoverable**: Clients can see the version directly in the URL
- **Simple to implement**: No additional headers or content negotiation required
- **Easy to route**: API gateways and reverse proxies can route by path prefix
- **Clear deprecation**: Old versions can be served from separate paths
- **Cache-friendly**: CDNs and browsers can cache different versions separately

### Current API Version

The Estate Manager API currently has one active version:

| Version | Status | Base Path | Notes |
|---------|--------|-----------|-------|
| v1 | Active | `/api/v1` | Current stable version, mounted at `settings.API_V1_STR` in `backend/app/core/config.py` |

The v1 router is defined in `backend/app/api/v1/api.py` and includes the following endpoint groups:
- `/auth` - Authentication endpoints
- `/members` - Member management endpoints
- `/properties` - Property/plot management endpoints
- `/contributions` - Contribution plan and billing endpoints
- `/payments` - Payment processing endpoints

### Semantic Versioning

The API follows semantic versioning principles:

- **Major version** (v1 → v2): Breaking changes that are not backward-compatible
- **Minor version** (v1.0 → v1.1): New features added in a backward-compatible manner
- **Patch version** (v1.0.0 → v1.0.1): Bug fixes and non-breaking changes

### Introducing a New Major Version

When a new major version is required:

1. **Create a new router** in `backend/app/api/v{version}/api.py`
2. **Update the main application** to include the new router with the appropriate prefix
3. **Document the changes** in the API changelog
4. **Update OpenAPI documentation** to reflect the new version
5. **Run parallel versions** - both v1 and v2 are served simultaneously during transition

Example of mounting a new version in `backend/app/main.py`:

```python
# v1 remains active
app.include_router(api_router, prefix=settings.API_V1_STR)

# v2 would be added as:
# from app.api.v2.api import api_router as v2_router
# app.include_router(v2_router, prefix="/api/v2")
```

### Deprecation Policy

When an API version is deprecated, the following process is followed:

1. **Announcement**: Deprecation is announced via:
   - API response headers (`Deprecation` and `Sunset`)
   - Release notes and documentation updates
   - Developer portal notifications

2. **Deprecation Response Headers**:
   ```
   Deprecation: true
   Sunset: Sat, 01 Jan 2027 00:00:00 GMT
   Link: <https://docs.estatemanager.co.ke/api/v2>; rel="successor-version"
   Warning: 299 - "API v1 is deprecated and will be removed on 2027-01-01"
   ```

3. **Sunset Timeline**:
   - **Announcement**: 6 months before deprecation
   - **Grace period**: 12 months of continued support
   - **End of life**: Version is removed from production

4. **Migration support**: Documentation and migration guides are provided for transitioning to newer versions.

### Backward Compatibility Rules

Understanding what constitutes a breaking change is critical for version management:

#### Breaking Changes (Require Major Version)

- Removing or renaming an endpoint
- Removing or renaming a request/response field
- Changing the data type of a field
- Making a previously optional field required
- Changing authentication or authorization requirements
- Removing HTTP status code support

#### Non-Breaking Changes (Minor/Patch Version)

- Adding new endpoints
- Adding new optional request fields
- Adding new fields to response objects
- Adding new HTTP status codes
- Adding new error codes
- Changing error message text

### Client Version Pinning and Negotiation

Clients should explicitly specify the API version in the URL:

```
GET /api/v1/members/123
Authorization: Bearer {token}
```

For version negotiation, clients may use the `Accept` header:

```
GET /api/v1/members/123
Accept: application/vnd.estatemanager.v1+json
Authorization: Bearer {token}
```

However, URL versioning takes precedence. The `Accept` header is reserved for future use when content negotiation may be needed.

### Version Discovery

The current API version can be discovered via:

1. **OpenAPI endpoint**: `GET /api/v1/openapi.json`
2. **Health check**: `GET /health` returns application version
3. **Root endpoint**: `GET /` provides API information

## Response Format

### Standard Response Structure

All API responses follow a consistent structure:

```json
{
  "success": true,
  "data": {},
  "message": "Success",
  "errors": null
}
```

### Success Response

```json
{
  "success": true,
  "data": {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com"
  },
  "message": "Member retrieved successfully",
  "errors": null
}
```

### Error Response

```json
{
  "success": false,
  "data": null,
  "message": "Validation failed",
  "errors": [
    {
      "code": "VALIDATION_ERROR",
      "message": "Invalid email format"
    }
  ]
}
```

> **Note**: The `field` attribute shown in earlier documentation examples is a planned optional addition to the `ErrorResponse` model. Currently, the `ErrorResponse` model in `backend/app/core/exceptions.py` only includes `code` and `message` fields.

### Pagination Response

```json
{
  "success": true,
  "data": {
    "items": [...],
    "total": 150,
    "page": 1,
    "size": 20,
    "pages": 8
  },
  "message": "Members retrieved successfully",
  "errors": null
}
```

## HTTP Status Codes

| Code | Description | Usage |
|------|-------------|-------|
| 200 | OK | Successful GET, PUT |
| 201 | Created | Successful POST |
| 204 | No Content | Successful DELETE |
| 400 | Bad Request | Validation errors |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Resource conflict (e.g., duplicate) |
| 422 | Unprocessable Entity | Request validation failed |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |
| 503 | Service Unavailable | External service unavailable |

## Error Handling

### Error Codes Catalog

The Estate Manager API uses a standardized error code system. Error codes are returned in the `errors[].code` field of the response envelope.

#### Implemented Error Codes

These error codes are currently emitted by the API handlers in `backend/app/core/exceptions.py`:

| Code | HTTP Status | Description | When Raised |
|------|-------------|-------------|-------------|
| `HTTP_ERROR` | 4xx | Standard HTTP error | When `HTTPException` is raised (e.g., 404 Not Found, 403 Forbidden) |
| `INTERNAL_ERROR` | 500 | Unexpected server error | When an unhandled `Exception` occurs (catch-all handler) |

#### Planned/Convention Error Codes

These error codes are defined as conventions for future use via `AppException`. They are not yet emitted by any handler but represent the intended error taxonomy:

| Code | HTTP Status | Description | When Raised (Planned) |
|------|-------------|-------------|----------------------|
| `VALIDATION_ERROR` | 400 | Input validation failed | When request data fails Pydantic validation or business rule validation |
| `AUTH_REQUIRED` | 401 | Authentication required | When no valid JWT token is provided or token is expired |
| `PERMISSION_DENIED` | 403 | Insufficient permissions | When authenticated user lacks required RBAC permissions |
| `RESOURCE_NOT_FOUND` | 404 | Resource does not exist | When a requested resource (member, property, etc.) is not found |
| `RESOURCE_CONFLICT` | 409 | Resource already exists | When creating a resource that would duplicate an existing one |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests | When client exceeds rate limit thresholds |

### Sample Error Responses by HTTP Status

#### 400 Bad Request

```json
{
  "success": false,
  "data": null,
  "message": "Invalid request parameters",
  "errors": [
    {
      "code": "HTTP_ERROR",
      "message": "Invalid query parameter: 'page' must be a positive integer"
    }
  ]
}
```

#### 401 Unauthorized

```json
{
  "success": false,
  "data": null,
  "message": "Authentication required",
  "errors": [
    {
      "code": "HTTP_ERROR",
      "message": "Not authenticated"
    }
  ]
}
```

#### 403 Forbidden

```json
{
  "success": false,
  "data": null,
  "message": "Access denied",
  "errors": [
    {
      "code": "HTTP_ERROR",
      "message": "User lacks required permissions"
    }
  ]
}
```

#### 404 Not Found

```json
{
  "success": false,
  "data": null,
  "message": "Resource not found",
  "errors": [
    {
      "code": "HTTP_ERROR",
      "message": "Member with id 999 not found"
    }
  ]
}
```

#### 409 Conflict

```json
{
  "success": false,
  "data": null,
  "message": "Resource conflict",
  "errors": [
    {
      "code": "HTTP_ERROR",
      "message": "Email already registered"
    }
  ]
}
```

#### 422 Unprocessable Entity

```json
{
  "success": false,
  "data": null,
  "message": "Request validation failed",
  "errors": [
    {
      "code": "HTTP_ERROR",
      "message": "Member ID must be a positive integer"
    }
  ]
}
```

#### 429 Too Many Requests

```json
{
  "success": false,
  "data": null,
  "message": "Rate limit exceeded",
  "errors": [
    {
      "code": "HTTP_ERROR",
      "message": "Rate limit exceeded: 100 requests per minute allowed"
    }
  ]
}
```

#### 500 Internal Server Error

```json
{
  "success": false,
  "data": null,
  "message": "Internal server error",
  "errors": [
    {
      "code": "INTERNAL_ERROR",
      "message": "An unexpected error occurred"
    }
  ]
}
```

#### 503 Service Unavailable

```json
{
  "success": false,
  "data": null,
  "message": "Service temporarily unavailable",
  "errors": [
    {
      "code": "HTTP_ERROR",
      "message": "Database connection unavailable"
    }
  ]
}
```

### Exception Handling

```python
class AppException(Exception):
    """
    Application exception with error code and status.
    
    Used for business logic errors that need to return a standardized
    error response to the client. This is the base exception for
    all custom application errors.
    
    Attributes:
        message: Human-readable error message
        code: Machine-readable error code for client handling
        status: HTTP status code (default 400 Bad Request)
    """
    
    def __init__(
        self, 
        message: str, 
        code: str, 
        status: int = status.HTTP_400_BAD_REQUEST,
    ):
        """
        Initialize the application exception.
        
        Args:
            message: Human-readable error message
            code: Machine-readable error code (e.g., "VALIDATION_ERROR")
            status: HTTP status code, defaults to 400 Bad Request
        """
        self.message = message
        self.code = code
        self.status = status
        super().__init__(self.message)
```

### Error Response Model

The `ErrorResponse` model in `backend/app/core/exceptions.py` defines the structure:

```python
class ErrorResponse(BaseModel):
    """
    Error response model for the envelope.
    
    Represents a single error in the errors array of the response.
    
    Attributes:
        code: Machine-readable error code
        message: Human-readable error message
    """
    
    code: str
    message: str
```

## Authentication

### JWT Token Format

- **Access Token**: 30-minute expiration
- **Refresh Token**: 7-day expiration
- **Algorithm**: RS256 (asymmetric)

### Authorization Header

```
Authorization: Bearer {token}
```

### Token Refresh

```
POST /api/v1/auth/refresh
{
  "refresh_token": "eyJhbGciOiJSUzI1NiIs..."
}
```

## Rate Limiting

### Default Limits

| Endpoint Type | Limit |
|---------------|-------|
| Public endpoints | 100/minute |
| Authenticated endpoints | 1000/minute |
| File uploads | 10/minute |
| Authentication | 5/minute |

### Rate Limit Headers

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1690000000
```

## Documentation

### OpenAPI 3.0 Specification

All endpoints are documented using OpenAPI 3.0 with:
- Example requests and responses
- Authentication requirements
- Error responses
- Rate limiting information

### Swagger UI

Available at `/docs` for interactive API exploration.

## Security

### Input Validation

- All inputs validated using Pydantic (Python) or Zod (TypeScript)
- SQL injection prevention via parameterized queries
- XSS protection via output encoding
- CSRF protection via tokens

### Security Headers

```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'
```

## Related Documents

- [Security Standards](SECURITY_STANDARDS.md)
- [Coding Standards](CODING_STANDARDS.md)
- [ADR-0004: JWT RBAC Auth](docs/architecture/adr/0004-jwt-rbac-auth.md)