# Pre-Deployment Security Audit — Interim Findings

Date: 2026-08-07  
Auditor: Independent Release Auditor / Principal Security Engineer  
Repository: Estate-Manager-254  
Commit under review: 98fcd5f52f629aa0df6aaeb0634aee79a2abfbb6  

## Executive Summary (Preliminary)

**GO/NO-GO: NO-GO — Blocking findings identified.**

Five (5) test failures were reproduced in the auth/rbac test suite. These are not style nits; they represent runtime contract violations that would break API consumers and indicate schema/model drift in at least one externally reachable module.

| Severity | Area | Finding |
|----------|------|---------|
| HIGH | API/Input Handling | Visitor check-in/check-out endpoints return 500 due to Pydantic response validation error (UUID vs string type mismatch on `checked_in_by`/`checked_out_by`) |
| MEDIUM | API/Input Handling | Security camera, incident, and patrol POST endpoints return 422 in tests due to missing required request fields or response schema mismatches |
| MEDIUM | Dependencies | `ecdsa` 0.19.2 has known timing-side-channel vulnerability (PYSEC-2026-1325 / CVE-2024-23342); no fix available upstream |

Evidence and recommended actions are below.

## Reproduced Test Failures

Command: `cd backend; python -m pytest tests/test_security_endpoints.py -v -x`

Result: **5 failed, 43 passed, 5 warnings in 613.17s**

### F-1: Visitor check-in/check-out response schema mismatch (HIGH)

**Tests:**  
- `test_check_in_visitor_accepts_security_role`  
- `test_check_out_visitor_accepts_security_role`

**Error:**
```
fastapi.exceptions.ResponseValidationError: 1 validation error:
{'type': 'string_type', 'loc': ('response', 'checked_in_by'), 'msg': 'Input should be a valid string', 'input': UUID('4a3712ad-4fee-494a-b6d7-ec0da32d817a')}
```

**Root cause:**  
- `backend/app/models/visitor.py` lines 96-101 declare `checked_in_by` and `checked_out_by` as `Mapped[Optional[UUID]]`.  
- `backend/app/schemas/combined_modules.py` lines 108-109 declare the response schema fields as `Optional[str]`.  
- The service layer (`backend/app/services/combined_services.py` lines 105-157) assigns a raw UUID to these fields.  
- Pydantic v2 rejects the UUID when serializing the response because the schema expects a string.

**Impact:** Externally reachable endpoints `/api/v1/visitor/{id}/check-in` and `/api/v1/visitor/{id}/check-out` return 500 in production when the response is validated.

**Recommended action:** Align the schema with the model. Change `checked_in_by` and `checked_out_by` in `VisitorLogResponse` to `Optional[UUID]` (and ensure JSON serialization via Pydantic’s `SerializeAsAny` or a custom encoder), or cast to `str` in the service layer before returning.

### F-2: Camera, incident, and patrol creation endpoints return 422 (MEDIUM)

**Tests:**
- `test_create_camera`
- `test_create_incident_func`
- `test_create_patrol_func`

**Error:** `assert 422 == 200` — Unprocessable Entity.

**Root cause (preliminary):** The tests supply a minimal payload. The 422 indicates either missing required request fields or a response serialization mismatch. The schemas and endpoint handlers need to be spot-checked for field requirements (`description`, `severity`, `location`, etc.) and the response model compatibility.

**Impact:** Legitimate POST requests from clients will fail with 422, indicating a contract mismatch between the API and its consumers/tests.

**Recommended action:** Review `backend/app/api/v1/endpoints/security.py` POST handlers for camera, incident, and patrol creation. Confirm request schema required fields and ensure response models match the ORM return types.

## Dependency Vulnerability

**Package:** `ecdsa` 0.19.2  
**CVE:** CVE-2024-23342 (PYSEC-2026-1325)  
**Description:** Minerva timing attack on P-256 curve; private key discovery possible via timing signatures.  
**Fix status:** No fix planned upstream; project considers side-channel attacks out of scope.  
**Impact:** Low-to-medium for this application (JWT uses RS256 via `python-jose`; `ecdsa` is a transitive dependency of `python-jose`). If an attacker can time JWT operations, key recovery is theoretically possible.

**Recommended action:**
- Document accepted risk in `SECURITY.md`.
- Prefer `python-jose` builds that avoid `ecdsa` for P-256 if possible, or migrate JWT entirely to Ed25519.
- Monitor upstream for any change in fix status.

## Other Observations (Non-blocking but Material)

1. **Test suite performance:** The security test file took >10 minutes to run. Some tests timed out in the harness. This slows CI and developer feedback. Investigate fixture setup (SQLite in-memory vs Postgres) and async test loop configuration.

2. **Coverage is partial:** `pip_audit_report.json` shows multiple modules at 0% coverage (e.g., `app/services/ai.py`, `app/services/governance.py`, `app/services/security.py`, `app/services/user.py`, `app/core/pipeline_integration.py`, `app/core/unified_deployment.py`). These include security-critical service layers.

3. **Logging inconsistency:** In `backend/app/api/v1/endpoints/auth.py`, `logger.warning(...)` is called at lines 100, 108, etc., but no logger is defined in that module. This will raise `NameError` at runtime when those branches execute, masking security events.

## Next Steps (Audit Continuation)

The following sections remain to be verified before final report:
- Configuration & secrets (partial — hardcoded secrets check passed; env var fail-fast pending)
- Data & database (encryption, least privilege, backups, migrations)
- Frontend (CSP headers, bundle secrets, SRI)
- Logging/monitoring/alerting (live run, log scrubbing, alert rules)
- CI/CD & release process (gates, rollback, promotion path)
- Documentation drift (all listed docs vs current code)
- Unverifiable-here items (live IdP, KMS, staging cluster)