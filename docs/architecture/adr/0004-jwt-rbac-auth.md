---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/standards/SECURITY_STANDARDS.md"
  - "docs/standards/API_STANDARDS.md"
---

# 0004. JWT with RBAC Authentication

Date: 2026-07-19

## Status

Accepted

## Context

The Estate Manager platform requires a secure authentication and authorization system that:
- Supports 15+ user roles
- Provides stateless authentication
- Enables resource-level permissions
- Integrates with M-PESA and other external services
- Complies with Kenya Data Protection Act 2019

## Decision

We will implement:
- **JWT tokens** for authentication
- **Role-Based Access Control (RBAC)** for authorization
- **Access tokens** with 30-minute expiration
- **Refresh tokens** with 7-day expiration
- **RS256** algorithm for production (asymmetric)

### Implementation

```python
# Authentication middleware
from fastapi import Depends, HTTPException
from jose import jwt

def get_current_user(token: str = Depends(oauth2_scheme)):
    """Extract and validate user from JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return get_user(user_id)
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def require_permissions(*permissions: str):
    """Decorator to require specific permissions."""
    def wrapper(user: User = Depends(get_current_user)):
        for permission in permissions:
            if not user.has_permission(permission):
                raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return wrapper

# Usage in endpoint
@app.get("/api/v1/members")
@require_permissions("members:read")
async def get_members(user: User = Depends(get_current_user)):
    return await member_service.get_all()
```

### Role Definitions

| Role | Permissions |
|------|-------------|
| Super Admin | All permissions |
| Estate Admin | All except system admin |
| Board Member | Read financials, governance |
| Finance Officer | Financial operations |
| Security Officer | Security operations |
| Maintenance Officer | Maintenance operations |
| Member | Own data, payments |
| Tenant | Limited member access |

## Consequences

### Positive
- Stateless authentication scales well
- RBAC provides fine-grained access control
- JWT standard is widely supported
- Short-lived tokens reduce security risk
- Refresh tokens enable seamless experience

### Negative
- Token revocation requires additional handling
- JWT size adds to request overhead
- Need to handle token refresh gracefully

## Alternatives Considered

| Option | Pros | Cons | Decision |
|--------|------|------|----------|
| Session-based auth | Simple | Not stateless | Rejected |
| OAuth2 (Auth0) | Managed | Vendor lock-in | Rejected |
| API keys | Simple | Not user-specific | Rejected |
| Basic auth | Simple | Not secure | Rejected |

## Related Decisions

- [ADR-0001](0001-tech-stack.md) - Technology stack
- [ADR-0003](0003-async-sqlalchemy-alembic.md) - Async SQLAlchemy/Alembic

## References

- [Security Standards](docs/standards/SECURITY_STANDARDS.md)
- [API Standards](docs/standards/API_STANDARDS.md)