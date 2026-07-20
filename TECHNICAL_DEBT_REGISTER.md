# Technical Debt Register

**Date:** 2026-07-20  
**Last Updated:** 2026-07-20

---

## Technical Debt Summary

| Priority | Count | Notes |
|----------|-------|-------|
| Critical | 0 | No critical debt |
| High | 2 | Security and test coverage |
| Medium | 5 | Code improvements needed |
| Low | 8 | Minor optimizations |

---

## High Priority Debt

| ID | Description | File Path | Affected Module | Root Cause | Effort | Blocking |
|----|-------------|-----------|-----------------|----------|--------|----------|
| TD-001 | CSRF protection not implemented for JWT stateless auth | backend/app/core/security.py | Security | JWT is stateless, CSRF tokens not added | 3 days | No |
| TD-002 | Frontend test coverage missing | frontend/src/app/** | Frontend | Tests not written | 5 days | No |

---

## Medium Priority Debt

| ID | Description | File Path | Affected Module | Root Cause | Effort | Blocking |
|----|-------------|-----------|-----------------|----------|--------|----------|
| TD-003 | AI agents use stub implementations | backend/app/ai/agents/__init__.py | AI | Implementation deferred to Phase 3 | 10 days | No |
| TD-004 | Excel import backend stub vs root implementation | backend/app/excel/__init__.py, excel/parser.py | Excel | Dual implementations, need consolidation | 2 days | No |
| TD-005 | Missing Celery worker implementation | backend/app/celery.py | Background Tasks | Deferred to Phase 2 | 3 days | No |
| TD-006 | Frontend component tests not written | frontend/src/components/*.tsx | Frontend | No test infrastructure | 2 days | No |
| TD-007 | API rate limit values hard-coded | backend/app/core/middleware.py | API | Default values used | 1 day | No |

---

## Low Priority Debt

| ID | Description | File Path | Affected Module | Root Cause | Effort | Blocking |
|----|-------------|-----------|-----------------|----------|--------|----------|
| TD-008 | Some TODO comments in code | backend/app/**/*.py | Various | Documentation placeholders | 1 day | No |
| TD-009 | Missing API examples in docs | docs/api.md | Documentation | Not prioritized | 1 day | No |
| TD-010 | No performance benchmarks | tests/ | Testing | Not implemented | 2 days | No |
| TD-011 | Limited error message detail | backend/app/core/exceptions.py | API | Generic error messages | 1 day | No |
| TD-012 | Some unused imports detected | backend/app/**/*.py | Code Quality | Cleanup not done | 1 day | No |
| TD-013 | Frontend type coverage incomplete | frontend/src/**/*.ts | Frontend | Some any types used | 2 days | No |
| TD-014 | No integration test fixtures | backend/tests/ | Testing | Not prioritized | 2 days | No |
| TD-015 | Mock data not consistent | database/seed/*.py | Database | Hardcoded values | 1 day | No |

---

## Debt Resolution Plan

### Sprint 1 (Next)
- TD-002: Add frontend test suite with Jest
- TD-004: Consolidate Excel parser implementations

### Sprint 2
- TD-001: Add CSRF protection for sensitive endpoints
- TD-003: Expand AI agent implementations

### Sprint 3
- TD-005: Implement Celery workers
- TD-006-007: Frontend component tests, rate limit config

---

## Debt Metrics

| Metric | Value | Target |
|--------|-------|--------|
| Total Debt Items | 15 | < 10 |
| Critical Debt | 0 | 0 |
| High Debt | 2 | 0 |
| Coverage Gap | ~25% | < 5% |
| Code Smells | Low | Low |

---

## Notes

- Technical debt is actively managed
- No critical or blocking debt identified
- Most debt is related to deferred implementation items
- Security debt is being tracked for compliance