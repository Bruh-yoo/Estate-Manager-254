---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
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

### Semantic Versioning

- Major version: Breaking changes
- Minor version: New features (backward compatible)
- Patch version: Bug fixes (backward compatible)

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
      "field": "email",
      "message": "Invalid email format"
    }
  ]
}
```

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

### Error Codes

| Code | Description |
|------|-------------|
| VALIDATION_ERROR | Input validation failed |
| AUTH_REQUIRED | Authentication required |
| PERMISSION_DENIED | Insufficient permissions |
| RESOURCE_NOT_FOUND | Resource does not exist |
| RESOURCE_CONFLICT | Resource already exists |
| RATE_LIMIT_EXCEEDED | Too many requests |
| INTERNAL_ERROR | Unexpected server error |

### Exception Handling

```python
class AppException(Exception):
    """
    Application exception with error code and status.
    
    Used for business logic errors that need to return a standardized
    error response to the client.
    """
    
    def __init__(self, message: str, code: str, status: int = 400):
        self.message = message
        self.code = code
        self.status = status
        super().__init__(self.message)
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