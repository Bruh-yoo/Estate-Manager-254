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
---

# Naming Conventions

## Overview

This document defines the naming conventions for the Estate Manager project. Consistent naming improves code readability and maintainability.

## Database Naming

### Tables

- Use **plural snake_case** for table names
- Use descriptive names that reflect the entity

```sql
-- Correct
members, properties, contributions, payments, security_incidents

-- Incorrect
member, property, contribution, payment, sec_inc
```

### Columns

- Use **snake_case** for column names
- Use singular form for foreign keys

```sql
-- Correct
first_name, last_name, email_address, member_id, property_id

-- Incorrect
firstName, lastName, emailAddress, memberId, propertyId
```

### Foreign Keys

- Format: `{referenced_table}_id`

```sql
-- Correct
member_id, property_id, contribution_id

-- Incorrect
user_id, prop_id, contrib_id
```

### Indexes

- Format: `idx_{table}_{column}`

```sql
-- Correct
idx_members_email, idx_properties_estate_id, idx_payments_date

-- Incorrect
idx_email, idx_prop_estate, idx_payment_date
```

### Constraints

- Primary key: `pk_{table}`
- Foreign key: `fk_{table}_{column}`
- Unique: `uq_{table}_{column}`
- Check: `ck_{table}_{description}`

## API Naming

### Endpoints

- Use **RESTful naming** with plural nouns
- Use **kebab-case** for multi-word paths

```
# Correct
GET /api/v1/members
GET /api/v1/members/{id}
POST /api/v1/members
GET /api/v1/security-incidents
GET /api/v1/financial-reports

# Incorrect
GET /api/v1/getMembers
POST /api/v1/createMember
GET /api/v1/member
```

### Path Parameters

- Use **snake_case** for path parameters

```
# Correct
/api/v1/members/{member_id}
/api/v1/properties/{property_id}

# Incorrect
/api/v1/members/{memberId}
/api/v1/properties/{propertyId}
```

### Query Parameters

- Use **snake_case** for query parameters

```
# Correct
?status=active&sort_by=created_at&order=desc

# Incorrect
?status=active&sortBy=createdAt&order=desc
```

## Code Naming

### Python

| Element | Convention | Example |
|---------|------------|---------|
| Variables | snake_case | `member_count`, `is_active` |
| Functions | snake_case | `get_member()`, `calculate_balance()` |
| Classes | PascalCase | `MemberService`, `PaymentProcessor` |
| Constants | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT`, `DEFAULT_TIMEOUT` |
| Private | _leading_underscore | `_internal_cache` |
| Protected | _leading_underscore | `_protected_method()` |

### TypeScript

| Element | Convention | Example |
|---------|------------|---------|
| Variables | camelCase | `memberCount`, `isActive` |
| Functions | camelCase | `getMember()`, `calculateBalance()` |
| Classes | PascalCase | `MemberService`, `PaymentProcessor` |
| Constants | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT` |
| Interfaces | PascalCase with I prefix | `IMember`, `IPayment` |
| Types | PascalCase | `MemberStatus`, `PaymentType` |
| Enums | PascalCase | `MemberStatus`, `PaymentMethod` |

## File Naming

### Python

- Use **snake_case** for module names
- Use **PascalCase** for class files when single-class

```
# Correct
user_service.py
payment_processor.py
models/
  member.py
  property.py

# Incorrect
UserService.py
paymentProcessor.py
```

### TypeScript

- Use **kebab-case** for component files
- Use **camelCase** for utility files

```
# Correct
user-card.tsx
member-list.tsx
utils/
  format-date.ts
  api-client.ts

# Incorrect
UserCard.tsx
MemberList.tsx
```

## Environment Variables

- Use **SCREAMING_SNAKE_CASE**
- Prefix with `ESTATE_MANAGER_` for clarity

```
# Correct
ESTATE_MANAGER_DATABASE_URL
ESTATE_MANAGER_REDIS_URL
ESTATE_MANAGER_JWT_SECRET
ESTATE_MANAGER_MPESA_API_KEY

# Incorrect
database_url
redisUrl
jwt_secret
```

## Git Branch Naming

- Use **kebab-case** with descriptive names
- Prefix with type: `feature/`, `fix/`, `hotfix/`, `release/`

```
# Correct
feature/member-authentication
fix/payment-validation
hotfix/security-patch
release/v1.0.0

# Incorrect
feature/MemberAuth
fix/payment
hotfix/security
```

## Git Commit Messages

Follow conventional commits format defined in `commitlint.config.js`:

```
# Format
type(scope): subject

# Examples
feat(auth): add JWT refresh token support
fix(payments): correct M-PESA callback handling
docs(api): update payment endpoint documentation
refactor(members): extract member service to separate module
```

## Related Documents

- [Coding Standards](CODING_STANDARDS.md)
- [API Standards](API_STANDARDS.md)
- [Git Standards](GIT_STANDARDS.md)