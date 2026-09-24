# Changelog

All notable changes to the Estate Manager project will be documented in this file.

## [Unreleased]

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
