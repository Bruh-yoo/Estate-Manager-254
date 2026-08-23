# Staging Readiness Execution Plan - Estate Manager 254

Bring **Estate Manager 254** to a verified staging-ready state by addressing verified blocking failures, reconciling configurations, and establishing a canonical staging environment.

## User Review Required

> [!IMPORTANT]
> - **Branching**: CI/CD workflows are being updated to use `master` instead of `main` to align with the repository's default branch.
> - **Staging Environment**: A new `docker-compose.staging.yml` is introduced as the canonical staging configuration. It disables hot-reloading and source bind-mounts for parity with production-like environments.
> - **CSP**: The frontend middleware uses `unsafe-inline` and `unsafe-eval` in its CSP. While this is often required by Next.js in certain configurations, it will be flagged in the security report.

## Proposed Changes

### Backend

#### [MODIFY] [auth.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/api/v1/endpoints/auth.py)
- Fixed missing `logger` import causing crashes on failed logins.

#### [MODIFY] [security.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/api/v1/endpoints/security.py)
- Fixed `HTTP 500` in `list_incidents` caused by ordering by non-existent `incident_time` column. Changed to `occurred_at`.

#### [MODIFY] [combined_modules.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/schemas/combined_modules.py)
- Standardized `UUID` types in `VisitorRegistrationResponse` and `VisitorLogResponse` to match SQLAlchemy models and prevent `ResponseValidationError`.

#### [MODIFY] [security.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/schemas/security.py)
- Aligned `PatrolLog` schemas with the database model (`route_name` instead of `area`, etc.).

#### [MODIFY] [test_security_endpoints.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/tests/test_security_endpoints.py)
- Fixed broken test data (`incident_time` -> `occurred_at`) and added missing required fields to prevent `HTTP 422` errors.

### Infrastructure & CI/CD

#### [NEW] [docker-compose.staging.yml](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/docker-compose.staging.yml)
- Created a secure staging configuration with healthchecks, restart policies, and no development-only features (reload/mounts).

#### [MODIFY] [ci.yml](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/.github/workflows/ci.yml)
- Reconciled branch names to `master` to ensure CI runs on the default branch.

### Documentation

#### [NEW] [STAGING_READINESS_CHANGELOG.md](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/STAGING_READINESS_CHANGELOG.md)
- Tracking all changes made during this audit.

#### [NEW] [STAGING_READINESS_REPORT.md](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/STAGING_READINESS_REPORT.md)
- Comprehensive readiness report with final verdict.

#### [NEW] [ISO_COMPLIANCE_MATRIX.md](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/ISO_COMPLIANCE_MATRIX.md)
- Mapping implemented controls to ISO standards.

## Verification Plan

### Automated Tests
- Run `pytest backend/tests/test_security_endpoints.py` to verify security fixes.
- Run `docker compose -f docker-compose.staging.yml config` to validate staging configuration.

### Manual Verification
- Inspect backend logs during startup to ensure no `ResponseValidationError` or missing logger crashes.
- Verify `/health` endpoint returns `200 OK` with correct version.
