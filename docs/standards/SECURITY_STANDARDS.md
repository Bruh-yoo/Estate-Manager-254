---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_standards:
  - "docs/standards/CODING_STANDARDS.md"
  - "docs/standards/API_STANDARDS.md"
  - "docs/governance/PRIVACY_POLICY.md"
  - "docs/governance/DATA_GOVERNANCE.md"
---

# Security Standards

## Overview

This document defines the security standards for the Estate Manager platform. All code and infrastructure must comply with these standards to ensure the security and privacy of user data.

## Authentication

### JWT Token Standards

- **Access Token Expiration**: 30 minutes
- **Refresh Token Expiration**: 7 days
- **Algorithm**: HS256 (default); RS256 (asymmetric) recommended for production
- **Token Storage**: HttpOnly, Secure, SameSite=Strict cookies

### Password Security

- **Hashing**: bcrypt with cost factor 12
- **Minimum Length**: 8 characters
- **Complexity**: At least one uppercase, one lowercase, one number
- **MFA**: TOTP and SMS support

```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash."""
    return pwd_context.verify(plain_password, hashed_password)
```

### Session Management

- Secure session tokens
- Session timeout after inactivity
- Concurrent session limits
- Session revocation on password change

## Authorization

### Role-Based Access Control (RBAC)

The system implements 15+ roles with granular permissions:

| Role | Description |
|------|-------------|
| Super Admin | Full system access |
| Estate Admin | Estate-level administration |
| Board Member | Governance and oversight |
| Finance Officer | Financial operations |
| Security Officer | Security operations |
| Maintenance Officer | Maintenance operations |
| Member | Basic member access |
| Tenant | Limited member access |

### Permission Model

```python
class Permission:
    """Permission model for RBAC."""
    
    def __init__(self, resource: str, action: str):
        self.resource = resource
        self.action = action  # read, write, delete, admin

# Example permissions
PERMISSIONS = {
    "members:read": "View member information",
    "members:write": "Create/edit members",
    "members:delete": "Delete members",
    "payments:read": "View payments",
    "payments:write": "Create/process payments",
}
```

### Resource-Level Permissions

- All API endpoints protected with `require_permissions` decorator
- UI elements conditionally rendered based on permissions
- Database queries filtered by user context

## Data Protection

### Encryption at Rest

- **Algorithm**: AES-256-GCM
- **Key Management**: AWS KMS or HashiCorp Vault
- **PII Fields**: Encrypted in database

```python
from cryptography.fernet import Fernet

class EncryptionService:
    """Service for encrypting sensitive data."""
    
    def encrypt(self, data: str) -> str:
        """Encrypt data using AES-256."""
        return self.fernet.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt data using AES-256."""
        return self.fernet.decrypt(encrypted_data.encode()).decode()
```

### Encryption in Transit

- **Protocol**: TLS 1.3
- **Certificate**: Let's Encrypt or commercial CA
- **HSTS**: Enabled with max-age 1 year

### PII Handling

- **Data Minimization**: Only collect necessary PII
- **Data Masking**: Mask in logs and UI
- **Data Retention**: 7 years for financial records, 3 years for other PII

## Input Validation

### SQL Injection Prevention

- Use parameterized queries via SQLAlchemy ORM
- Never use string concatenation for queries

```python
# Correct - parameterized query
result = await db.execute(
    select(Member).where(Member.email == email)
)

# Incorrect - vulnerable to SQL injection
query = f"SELECT * FROM members WHERE email = '{email}'"
```

### XSS Prevention

- Output encoding for all user inputs
- Content Security Policy (CSP) headers
- Input sanitization

### CSRF Protection

- CSRF tokens for state-changing operations
- SameSite cookie attribute
- Origin validation

## Security Headers

```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: geolocation=(), microphone=(), camera=()
```

## Audit Logging

### Log Events

All critical actions are logged:

- User authentication (login, logout, failed attempts)
- Data access (view, modify, delete)
- Financial transactions
- Security events
- Administrative actions

### Log Format

```json
{
  "timestamp": "2026-07-19T08:30:00Z",
  "user_id": 123,
  "action": "member.update",
  "resource": "member:456",
  "ip_address": "192.168.1.1",
  "user_agent": "Mozilla/5.0...",
  "status": "success",
  "metadata": {}
}
```

## Vulnerability Management

### Dependency Scanning

- **Tool**: pip-audit for Python, npm audit for Node.js
- **Schedule**: Weekly automated scans
- **Remediation**: Critical within 24h, High within 7 days

### Security Testing

- **Static Analysis**: bandit for Python, ESLint security plugin for TypeScript
- **Dynamic Analysis**: OWASP ZAP for API testing
- **Penetration Testing**: Annual third-party assessment

## Compliance

### Kenya Data Protection Act (2019)

- Data processing agreements
- Data subject rights implementation
- Breach notification procedures
- Data protection impact assessments

### GDPR

- Lawful basis documentation
- Data processing records
- Privacy by design
- Data transfer mechanisms

## Related Documents

- [Coding Standards](CODING_STANDARDS.md)
- [API Standards](API_STANDARDS.md)
- [Privacy Policy](docs/governance/PRIVACY_POLICY.md)
- [Data Governance](docs/governance/DATA_GOVERNANCE.md)