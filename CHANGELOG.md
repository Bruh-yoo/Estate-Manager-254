# Changelog

All notable changes to the Estate Manager project will be documented in this file.

## [Unreleased]

### Push preparation (2026-12-28)
- Added estate-scoped visitor pending/approve/reject APIs and the administration review tab; review responses omit visitor ID fields.
- Removed the seed script's random-password fallback; `SEED_DEFAULT_PASSWORD` is mandatory for any seed run and existing passwords are not reset.
- Bound MFA and password-reset token tenant claims before protected user lookup; register server-side JTI state only for access tokens issued after verified MFA/recovery/WebAuthn or MFA-authenticated refresh.
- Conditioned CSP `upgrade-insecure-requests` and HSTS on HTTPS requests, including trusted `X-Forwarded-Proto: https`.
- Added a test guard that refuses `estate_db` as the test target and clarified the dedicated Postgres test DB in setup docs.
- Verification: 26 focused backend tests passed on `test_estate_db`; 59 frontend tests passed; frontend type-check, production build, full workspace lint, and Python compile checks passed. The full backend suite and CI were not run.
- No migration, seed, image rebuild, container restart, commit, push, or deployment was performed in this preparation.
- RLS for `users` and `maintenance_requests`, migration-019 tracking, full schema parity, full CI/CD run diagnosis, and production UAT remain open.

### Security & Audit (2026-09-20 to 2026-09-22)
- Red-Team Static Security Audit completed
- DHI Migration: Backend container to dhi.io/python:3.11.16-debian13
- Weaviate Implementation: Full vector store integration with multi-tenant security
- Makefile added for development workflow

### Bug Fixes
- Fixed JWT test key corruption
- ESLint prettier config fixes
- Frontend formatting fixes
- Added webauthn test

### Test Results
- 186/193 tests passing (96.4%)
- 125/125 security tests passing
- 7 remaining failures in BOLA/IDOR and RBAC tests

## [2026-08-23] - AI Production Readiness

### Added
- Weaviate v4 client migration
- Production RAG path (no ChromaDB in production)
- Health routes: /health/ai, /health/ai/ready
- Multi-tenant security for vector store

### Fixed
- Removed mock AI from production endpoints
- Fixed test database configuration

## [2026-08-04] - Documentation Audit

### Fixed
- Frontend port standardization (4028)
- DATABASE_URL scheme corrections
- CI deploy job artifact reference fix
- README directory tree accuracy

## [2026-07-20] - Initial Implementation

### Added
- QuickBooks OAuth integration
- GL account mapping
- API endpoints for QuickBooks

## Legacy

See git history for earlier commits.

## [Unreleased]

### Security and database remediation handoff (2027-01-02)
- Added separate ordinary and privileged database URL configuration names.
- Added initial ordinary/privileged PostgreSQL role and session separation work.
- Removed application-side RLS bypass activation from the partial implementation; database role-based RLS remains under review.
- Added Alembic merge and forward revisions `020_merge_019_security_heads`, `021_role_based_rls`, and `022_audit_chain_v2`.
- Added partial per-estate/global audit chain metadata and chain-head model work.
- Added test isolation requirements and 80% coverage gates.
- Migration execution, PostgreSQL RLS verification, audit concurrency testing, GitHub protected environment setup, and production deployment remain blocked.
- See `HANDOFF_SECURITY_DATABASE_REMEDIATION.md` for the complete remaining work and approval gates.
