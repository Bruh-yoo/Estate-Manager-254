---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/requirements/PHASE_0_FOUNDATION.md"
  - "docs/standards/CODING_STANDARDS.md"
---

# 0001. Technology Stack Selection

Date: 2026-07-19

## Status

Accepted

## Context

The Estate Manager project requires a modern, scalable, and maintainable technology stack that can support:
- Web and mobile applications
- Real-time features
- AI integration
- High performance (500+ concurrent users)
- Security and compliance requirements

## Decision

We have selected the following technology stack:

### Backend
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL 15+
- **Cache**: Redis 7+
- **Task Queue**: Celery
- **ORM**: SQLAlchemy (async)
- **Validation**: Pydantic

### Frontend
- **Framework**: Next.js 16 (React 19)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **Components**: shadcn/ui
- **State Management**: React Query + Zustand

### Mobile
- **Framework**: React Native with Expo
- **Language**: TypeScript
- **State Management**: React Query
- **Offline**: AsyncStorage/Realm

### AI
- **LLM**: OpenAI API (GPT-4)
- **Framework**: LangChain
- **Embeddings**: text-embedding-ada-002
- **Vector DB**: Pinecone/Weaviate

### Infrastructure
- **Containerization**: Docker
- **Orchestration**: Kubernetes
- **IaC**: Terraform
- **CI/CD**: GitHub Actions

## Consequences

### Positive
- FastAPI provides excellent performance and automatic OpenAPI docs
- Next.js 16 with React 19 offers modern features and performance (upgraded from 15; pinned at 16.2.10 per `frontend/package.json`)
- React Native allows code sharing between mobile platforms
- PostgreSQL and Redis are proven, scalable technologies
- Python ecosystem has strong AI/ML support

### Negative
- Multiple technology stacks increase complexity
- React Native may have performance limitations for complex features
- OpenAI API costs need monitoring
- Learning curve for new team members

## Alternatives Considered

| Option | Pros | Cons | Decision |
|--------|------|------|----------|
| Django | Mature, batteries-included | Less performant, not async-first | Rejected |
| Node.js/NestJS | TypeScript full-stack | Less mature AI ecosystem | Rejected |
| Flutter | Better mobile performance | No web code sharing | Rejected |
| AWS Lambda | Serverless, scalable | Cold starts, vendor lock-in | Rejected |

## Related Decisions

- [ADR-0002](0002-monorepo-structure.md) - Monorepo structure
- [ADR-0003](0003-async-sqlalchemy-alembic.md) - Async SQLAlchemy/Alembic
- [ADR-0004](0004-jwt-rbac-auth.md) - JWT RBAC authentication

## References

- [Technology Stack](docs/TECHNOLOGY_STACK.md)
- [Coding Standards](docs/standards/CODING_STANDARDS.md)