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

# 0002. Monorepo Structure

Date: 2026-07-19

## Status

Accepted

## Context

The Estate Manager project consists of multiple components:
- Backend API (Python/FastAPI)
- Frontend web app (Next.js/TypeScript)
- Mobile app (React Native/TypeScript)
- AI services (Python)
- Infrastructure (Terraform/Kubernetes)

We need a structure that allows:
- Shared code and configuration
- Independent development and deployment
- Consistent tooling across components
- Easy onboarding for new developers

## Decision

We will use a monorepo structure with the following organization:

```
Estate-Manager/
├── .github/
│   └── workflows/
├── docs/
├── backend/
│   ├── app/
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   └── package.json
├── mobile/
│   ├── src/
│   └── package.json
├── ai/
│   ├── agents/
│   └── services/
├── database/
│   └── init/
├── docker/
├── kubernetes/
├── terraform/
└── scripts/
```

### Key Decisions

1. **Single repository** for all code
2. **Independent Dockerfiles** for each service
3. **Shared configuration** in root (ESLint, Prettier, etc.)
4. **Separate package management** (Poetry for Python, npm for Node.js)

## Consequences

### Positive
- Single source of truth for all code
- Easy cross-component changes
- Shared tooling and configuration
- Simplified dependency management
- Atomic commits across components

### Negative
- Larger repository size
- Potential for cross-component conflicts
- More complex CI/CD for independent deployments
- Need for careful access control

## Alternatives Considered

| Option | Pros | Cons | Decision |
|--------|------|------|----------|
| Separate repos | Independent, smaller | Complex coordination | Rejected |
| Polyrepo | Team autonomy | No code sharing | Rejected |
| Nx workspace | Advanced tooling | Learning curve | Rejected |

## Related Decisions

- [ADR-0001](0001-tech-stack.md) - Technology stack
- [ADR-0003](0003-async-sqlalchemy-alembic.md) - Async SQLAlchemy/Alembic

## References

- [Repository Structure](docs/requirements/PHASE_0_FOUNDATION.md#repository-structure)
- [Coding Standards](docs/standards/CODING_STANDARDS.md)