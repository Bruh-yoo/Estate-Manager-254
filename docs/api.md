# API Documentation

## Release Notes (2026-08-04)

### Verified API Runtime Baseline
- **Local API host**: `http://localhost:8000`
- **Docs endpoints**: Swagger UI and ReDoc are available from the FastAPI service once the backend is started
- **Auth regression proof**: the Postgres-backed auth suite passed with `5 passed, 48 warnings in 21.35s`

### Current API Status
- **Authentication**: verified in the real runtime path
- **Core CRUD endpoints**: organized in the FastAPI router structure
- **Documentation posture**: the OpenAPI docs and endpoint reference remain the canonical contract surface

## Overview

Estate Manager API is a RESTful API built with FastAPI, providing endpoints for all system functionality. The API follows modern best practices including:

- JWT-based authentication
- Role-based access control (RBAC)
- Standardized response envelope format
- Request rate limiting
- Comprehensive error handling
- Automatic OpenAPI documentation

## Base URL

```
https://api.estatemanager.co.ke/api/v1
```

## Authentication

All API endpoints require JWT authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your_jwt_token>
```

### Token Types

- **Access Token** - Short-lived (30 minutes), used for API requests
- **Refresh Token** - Long-lived (7 days), used to obtain new access tokens

### Token Payload Structure

```json
{
  "exp": 1721345600,
  "sub": "user-uuid",
  "permissions": ["members:read", "payments:create"],
  "type": "access"
}
```

## Response Format

All responses follow a consistent format:

```json
{
  "success": true,
  "data": {},
  "message": "Operation successful",
  "errors": null
}
```

### Success Response

```json
{
  "success": true,
  "data": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "email": "user@example.com"
  },
  "message": "User created successfully",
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
      "message": "Email is required"
    }
  ]
}
```

## Endpoints

> **Interactive docs**: Once the backend is running, the full endpoint reference with request/response schemas is available at `http://localhost:8000/api/v1/docs` (Swagger UI) and `http://localhost:8000/api/v1/redoc` (ReDoc). The tables below are a navigational summary.

### Authentication

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/auth/login` | Authenticate user and return tokens | No |
| POST | `/auth/register` | Register a new user | No |
| POST | `/auth/refresh` | Refresh access token | No |
| POST | `/auth/logout` | Logout user (invalidate token) | Yes |
| POST | `/auth/password-reset/request` | Request password reset email | No |
| POST | `/auth/password-reset/confirm` | Confirm password reset with token | No |

#### Login Request

```json
{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

#### Login Response

```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 1800
  },
  "message": "Login successful"
}
```

### Members

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/members` | List all members (paginated) | Yes |
| GET | `/members/{id}` | Get member by ID | Yes |
| POST | `/members` | Create member | Yes |
| PUT | `/members/{id}` | Update member | Yes |
| DELETE | `/members/{id}` | Delete member | Yes |

#### Member Response

```json
{
  "success": true,
  "data": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "member_number": "MEM001",
    "id_number": "12345678",
    "kra_pin": "A123456789B",
    "address": "Plot 1, Block A",
    "status": "active"
  },
  "message": "Success"
}
```

### Properties

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/properties` | List all plots (paginated) | Yes |
| GET | `/properties/{id}` | Get plot by ID | Yes |
| POST | `/properties` | Create plot | Yes |
| PUT | `/properties/{id}` | Update plot | Yes |
| DELETE | `/properties/{id}` | Delete plot | Yes |

#### Property Response

```json
{
  "success": true,
  "data": {
    "id": 1,
    "plot_number": "PLOT-001",
    "block": "A",
    "size_sq_m": 500.00,
    "category": "residential",
    "type": "detached",
    "status": "available"
  },
  "message": "Success"
}
```

### Contributions

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/contributions` | List all contributions (paginated) | Yes |
| GET | `/contributions/{id}` | Get contribution by ID | Yes |
| POST | `/contributions` | Create contribution | Yes |
| PUT | `/contributions/{id}` | Update contribution | Yes |
| DELETE | `/contributions/{id}` | Delete contribution | Yes |

#### Contribution Response

```json
{
  "success": true,
  "data": {
    "id": 1,
    "plot_id": 1,
    "member_id": "123e4567-e89b-12d3-a456-426614174000",
    "due_date": "2024-01-15",
    "amount_due": 5000.00,
    "amount_paid": 0.00,
    "penalty_applied": 0.00,
    "carry_forward": 0.00,
    "status": "pending"
  },
  "message": "Success"
}
```

### Payments

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/payments` | List all payments (paginated) | Yes |
| GET | `/payments/{id}` | Get payment by ID | Yes |
| POST | `/payments` | Create payment | Yes |
| DELETE | `/payments/{id}` | Delete payment | Yes |

#### Payment Response

```json
{
  "success": true,
  "data": {
    "id": 1,
    "member_id": "123e4567-e89b-12d3-a456-426614174000",
    "contribution_id": 1,
    "amount": 5000.00,
    "payment_date": "2024-01-15",
    "payment_method": "mpesa",
    "status": "completed"
  },
  "message": "Success"
}
```

### Finance

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/finance/summary` | Financial summary dashboard | Yes |
| GET | `/finance/gl-accounts` | List general ledger accounts | Yes |
| GET | `/finance/transactions` | List transactions (paginated) | Yes |
| POST | `/finance/transactions` | Create transaction | Yes |

### Maintenance

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/maintenance` | List maintenance requests | Yes |
| GET | `/maintenance/{id}` | Get request by ID | Yes |
| POST | `/maintenance` | Create maintenance request | Yes |
| PUT | `/maintenance/{id}` | Update request | Yes |

### Security

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/security/incidents` | List security incidents | Yes |
| POST | `/security/incidents` | Report incident | Yes |
| GET | `/security/cameras` | List CCTV cameras | Yes |

### Governance

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/governance/meetings` | List board meetings | Yes |
| POST | `/governance/meetings` | Create meeting | Yes |
| GET | `/governance/resolutions` | List resolutions | Yes |
| POST | `/governance/resolutions` | Create resolution | Yes |

### Visitor Management

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/visitor` | List visitor records | Yes |
| POST | `/visitor` | Register visitor | Yes |
| PUT | `/visitor/{id}/checkout` | Check out visitor | Yes |

### Gate Control

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/gate/access-log` | List gate access events | Yes |
| POST | `/gate/open` | Trigger gate open | Yes |

### Communications

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/communications/sms` | Send SMS | Yes |
| POST | `/communications/email` | Send email | Yes |
| POST | `/communications/whatsapp` | Send WhatsApp message | Yes |

### AI / EstateGPT

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/ai/chat` | Chat with EstateGPT | Yes |
| POST | `/ai/agents/{agent}` | Run specialist AI agent | Yes |
| GET | `/ai/advanced/status` | AI service health | Yes |

### Excel Import

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/excel/upload` | Upload Excel workbook | Yes |
| POST | `/excel/validate` | Validate workbook structure | Yes |
| POST | `/excel/preview` | Preview parsed data | Yes |

### QuickBooks

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/quickbooks/auth` | Initiate OAuth2 flow | Yes |
| GET | `/quickbooks/callback` | OAuth2 callback | No |
| POST | `/quickbooks/sync` | Sync GL accounts | Yes |

---

## Error Codes

| Code | Description | HTTP Status |
|------|-------------|------------|
| VALIDATION_ERROR | Request validation failed | 400 |
| AUTHENTICATION_ERROR | Invalid or missing authentication | 401 |
| AUTHORIZATION_ERROR | Insufficient permissions | 403 |
| NOT_FOUND | Resource not found | 404 |
| RATE_LIMIT_EXCEEDED | Too many requests | 429 |
| INTERNAL_ERROR | Internal server error | 500 |

---

## Rate Limiting

API endpoints are rate-limited:

- **General endpoints**: 100 requests per minute
- **Authentication endpoints**: 10 requests per minute

Rate limit headers are included in responses:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1721345600
```

---

## Versioning

API versioning is handled through the URL path. Current version: `v1`

```
/api/v1/members
```

---

## OpenAPI Documentation

Interactive API documentation is available at:
- Swagger UI: `/api/v1/docs`
- ReDoc: `/api/v1/redoc`

---

## Health Check

```
GET /health
```

Response:
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

---

## Pagination

List endpoints support pagination via query parameters:

```
GET /api/v1/members?skip=0&limit=100
```

- `skip`: Number of records to skip (default: 0)
- `limit`: Maximum number of records to return (default: 100, max: 100)

---

## Filtering

Some endpoints support filtering:

```
GET /api/v1/contributions?status=pending&member_id=123e4567-e89b-12d3-a456-426614174000
```

---

## Webhooks

### M-PESA Callback

M-PESA will send payment callbacks to:

```
POST /api/v1/webhooks/mpesa
```

Payload:
```json
{
  "transaction_id": "NIF23456789",
  "amount": 5000.00,
  "phone_number": "254712345678",
  "status": "completed",
  "result_code": 0,
  "result_description": "Success"
}