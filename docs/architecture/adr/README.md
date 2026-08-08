---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
---

# Architecture Decision Records

## Overview

This directory contains Architecture Decision Records (ADRs) for the Estate Manager project. ADRs document significant architectural decisions made during the project and now reflect the verified runtime baseline: the frontend runs on Next.js 16 on port 4028, and the backend auth suite has been validated against the PostgreSQL async DB path.

## Index

| Number | Title | Date | Status |
|--------|-------|------|--------|
| 0001 | Technology Stack Selection | 2026-07-19 | Accepted |
| 0002 | Monorepo Structure | 2026-07-19 | Accepted |
| 0003 | Async SQLAlchemy with Alembic | 2026-07-19 | Accepted |
| 0004 | JWT with RBAC Authentication | 2026-07-19 | Accepted |

## Template

Use `0000-template.md` as the template for new ADRs.

## Process

1. Create new ADR with next number
2. Fill in context, decision, consequences
3. Get approval from technical lead
4. Update this index
5. Link from related documents

## Related Documents

- [Phase 1 Architecture](PHASE_1_ARCHITECTURE.md)
- [Decision Log](../governance/DECISION_LOG.md)
- [Coding Standards](../../standards/CODING_STANDARDS.md)