---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/standards/CODING_STANDARDS.md"
  - "docs/standards/TESTING_STANDARDS.md"
---

# 0003. Async SQLAlchemy with Alembic

Date: 2026-07-19

## Status

Accepted

## Context

The Estate Manager backend requires:
- High performance for concurrent users
- Async I/O for external API calls
- Database migrations for schema evolution
- Type safety for database models

We evaluated options for database access and migration management.

## Decision

We will use:
- **SQLAlchemy 2.0** with async support
- **Alembic** for database migrations
- **asyncpg** as the PostgreSQL driver

### Implementation

```python
# Database configuration
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/db"

engine = create_async_engine(DATABASE_URL, echo=True)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Model definition
from sqlalchemy import Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Member(Base):
    __tablename__ = "members"
    
    id = Column(Integer, primary_key=True)
    member_number = Column(String(20), unique=True, nullable=False)
    phone = Column(String(20))
```

### Migration Configuration

Alembic is configured in `backend/alembic/` with:
- Async migration support
- Autogenerate from models
- Separate migration files per table

## Consequences

### Positive
- Full async support for high concurrency
- Automatic OpenAPI documentation from Pydantic
- Alembic provides reliable migrations
- Type hints throughout the stack
- Connection pooling built-in

### Negative
- Async debugging can be complex
- Alembic async support requires careful configuration
- Learning curve for SQLAlchemy 2.0

## Alternatives Considered

| Option | Pros | Cons | Decision |
|--------|------|------|----------|
| SQLAlchemy sync | Simpler | Not async | Rejected |
| Tortoise ORM | Native async | Less mature | Rejected |
| Prisma | Type-safe | Not Python-native | Rejected |
| Raw SQL | Performance | No ORM benefits | Rejected |

## Related Decisions

- [ADR-0001](0001-tech-stack.md) - Technology stack
- [ADR-0004](0004-jwt-rbac-auth.md) - JWT RBAC authentication

## References

- [Coding Standards](docs/standards/CODING_STANDARDS.md)
- [Testing Standards](docs/standards/TESTING_STANDARDS.md)