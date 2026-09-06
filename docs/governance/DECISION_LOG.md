---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/architecture/adr/"
  - "docs/governance/PROJECT_CHARTER.md"
---

# Decision Log

## Overview

This document records key decisions made during the Estate Manager project. Each decision is documented with context, options considered, and rationale.

## Decision Template

| Field | Description |
|-------|-------------|
| ID | Unique decision identifier |
| Date | When the decision was made |
| Decision Maker | Person or group making the decision |
| Category | Technical, Business, Compliance, or Operational |
| Status | Proposed, Accepted, Rejected, or Superseded |

## Key Decisions

### Technical Decisions

| ID | Date | Decision | Category | Status | Reference |
|----|------|----------|----------|--------|-----------|
| D001 | 2026-07-19 | Use FastAPI for backend API | Technical | Accepted | [ADR-0001](docs/architecture/adr/0001-tech-stack.md) |
| D002 | 2026-07-19 | Use Next.js 16 for frontend (later upgraded from 15) | Technical | Accepted | [ADR-0001](docs/architecture/adr/0001-tech-stack.md) |
| D003 | 2026-07-19 | Use PostgreSQL 15 for database | Technical | Accepted | [ADR-0001](docs/architecture/adr/0001-tech-stack.md) |
| D004 | 2026-07-19 | Use Redis 7 for caching | Technical | Accepted | [ADR-0001](docs/architecture/adr/0001-tech-stack.md) |
| D005 | 2026-07-19 | Use React Native for mobile | Technical | Accepted | [ADR-0001](docs/architecture/adr/0001-tech-stack.md) |
| D006 | 2026-07-19 | Use monorepo structure | Technical | Accepted | [ADR-0002](docs/architecture/adr/0002-monorepo-structure.md) |
| D007 | 2026-07-19 | Use async SQLAlchemy with Alembic | Technical | Accepted | [ADR-0003](docs/architecture/adr/0003-async-sqlalchemy-alembic.md) |
| D008 | 2026-07-19 | Use JWT with RBAC for auth | Technical | Accepted | [ADR-0004](docs/architecture/adr/0004-jwt-rbac-auth.md) |
| D009 | 2026-07-19 | Use M-PESA Daraja API for payments | Technical | Accepted | - |
| D010 | 2026-07-19 | Use OpenAI GPT-4 for AI features | Technical | Accepted | - |

### Business Decisions

| ID | Date | Decision | Category | Status | Reference |
|----|------|----------|----------|--------|-----------|
| D011 | 2026-07-19 | Target Kenyan gated communities | Business | Accepted | [PROJECT_CHARTER.md](PROJECT_CHARTER.md) |
| D012 | 2026-07-19 | Support 500+ concurrent users | Business | Accepted | [RISK_REGISTER.md](RISK_REGISTER.md) |
| D013 | 2026-07-19 | Implement 15+ user roles | Business | Accepted | [SECURITY_STANDARDS.md](docs/standards/SECURITY_STANDARDS.md) |
| D014 | 2026-07-19 | 95%+ test coverage target | Business | Accepted | [TESTING_STANDARDS.md](docs/standards/TESTING_STANDARDS.md) |

### Compliance Decisions

| ID | Date | Decision | Category | Status | Reference |
|----|------|----------|----------|--------|-----------|
| D015 | 2026-07-19 | Comply with Kenya Data Protection Act 2019 | Compliance | Accepted | [PRIVACY_POLICY.md](PRIVACY_POLICY.md) |
| D016 | 2026-07-19 | Implement GDPR for EU users | Compliance | Accepted | [PRIVACY_POLICY.md](PRIVACY_POLICY.md) |
| D017 | 2026-07-19 | 30-day CCTV retention period | Compliance | Accepted | [DISASTER_RECOVERY.md](DISASTER_RECOVERY.md) |

## Decision Review

### Review Schedule
- Monthly: All decisions reviewed for relevance
- Quarterly: Stakeholder review of major decisions
- Annually: Full decision log audit

### Change Process
When a decision needs to be changed:
1. Create new ADR documenting the change
2. Update this decision log
3. Communicate to all stakeholders
4. Update affected code and documentation

## Related Documents

- [Architecture Decision Records](docs/architecture/adr/)
- [Project Charter](PROJECT_CHARTER.md)
- [Risk Register](RISK_REGISTER.md)