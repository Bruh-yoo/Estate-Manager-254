# Pipeline Integration and Documentation Update Plan

This plan aims to synchronize the actual project implementation with the Phase 0-3 pipeline configuration and ensure all documentation is up-to-date with recent remediation efforts.

## User Review Required

> [!IMPORTANT]
> - **New Endpoint Files**: I will be creating `visitor.py`, `communications.py`, and `gate.py` in `backend/app/api/v1/endpoints/`. These will be populated with core CRUD operations to fulfill the Phase 2 requirements as stated in the project reports.
> - **Pipeline Config Adjustment**: I will update the `PipelineConfig` to accurately reflect the 49 verified modules and currently registered endpoints.

## Open Questions

- Are there specific business rules for `visitor_registrations` (e.g., auto-approval for certain members) that should be included in the initial stubs?

## Proposed Changes

### [Backend] - API Synchronization

#### [NEW] [visitor.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/api/v1/endpoints/visitor.py)
- Implement endpoints for `VisitorRegistration` and `VisitorLog`.

#### [NEW] [communications.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/api/v1/endpoints/communications.py)
- Implement endpoints for message sending and template management.

#### [NEW] [gate.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/api/v1/endpoints/gate.py)
- Implement endpoints for gate access control (leveraging `GateEntry`).

#### [MODIFY] [api.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/api/v1/api.py)
- Register the new `visitor`, `communications`, and `gate` routers.

#### [MODIFY] [pipeline_integration.py](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/backend/app/core/pipeline_integration.py)
- Update module list and endpoint count to match the new files.

---

### [Documentation] - Status Alignment

#### [MODIFY] [README.md](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/README.md)
- Update "Phase 2 Status" to reflect 100% completion of AI Platform, Finance, and Core Services.
- Highlight the availability of the new `DELETE` endpoints and background task processing (Celery).

#### [MODIFY] [PHASE_2_STATUS_COMPLETE.md](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/PHASE_2_STATUS_COMPLETE.md)
- Ensure all checkboxes reflect the current state after remediation.

#### [MODIFY] [MASTER_COMPLETION_REPORT.md](file:///C:/Users/Administrator/StudioProjects/Estate-Manager-254/MASTER_COMPLETION_REPORT.md)
- Update with the latest audit results and fixes.

## Verification Plan

### Automated Tests
- Run `validate_pipeline.py`: Expect 7/7 checks passed with zero warnings.
- Run `pytest backend/tests/`: Ensure no regressions in existing tests.

### Manual Verification
- Check `/api/v1/docs` (Swagger) to confirm the new routers (`/visitor`, `/communications`, `/gate`) are visible and documented.
