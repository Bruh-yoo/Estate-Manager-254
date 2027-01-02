# Estate Manager 254 — Security and Database Remediation Handoff

**Date:** 2027-01-02
**Branch:** `rebuild/clean-env`
**Status:** PARTIAL IMPLEMENTATION — NOT READY TO COMMIT, PUSH, DEPLOY, OR RUN DATABASE MIGRATIONS

**Latest audit:** 2027-01-02 — separate ordinary/privileged session code, role migration files,
and audit-chain migration files have been added; PostgreSQL, full-suite, and release verification remain incomplete.

## 1. Objective

This handoff contains the partial implementation of the complete security/database remediation. The next developer must finish, test, and review the remaining work. No database migration or deployment is authorized.

## 2. Repository state at handoff

- A merge commit is complete: HEAD `178797a754eb2d4aa2fa985f0abacf4938e0b4b1`.
- The branch is not published or committed beyond existing repository history.
- No merge is currently in progress.
- No staged changes are present.
- The implementation is in the unstaged worktree.
- Untracked paths are present:
  - `alembic-check.txt`
  - `backend/tests/test_refresh_mfa_claims.py`
  - `database/test-init/`
  - a malformed activation-command filename beginning `s -ExecutionPolicy RemoteSigned)`

Do not stage all files. Review and retain only files that belong in the final change set.

## 3. What has been implemented

### 3.1 PostgreSQL role model preparation

- The migration role architecture now names:
  - `estate_app_role`
  - `estate_superadmin_role`
- [database/init/01_init.sh](database/init/01_init.sh) creates ordinary and superadmin login roles without fallback passwords.
- Docker Compose passes ordinary and privileged database credential variables.
- The repository environment examples contain variable names for separate ordinary and privileged database configuration.

### 3.2 SQLAlchemy session separation

- [session.py](backend/app/db/session.py) contains separate ordinary and privileged engine/factory globals.
- `SUPERADMIN_DATABASE_URL` is an explicit privileged URL setting.
- Ordinary sessions verify that they are not members of `estate_superadmin_role`.
- Privileged sessions verify `pg_has_role(current_user, 'estate_superadmin_role', 'MEMBER')`.
- The app-bypass ContextVar and GUC setters were removed from application session code.

### 3.3 MFA/RBAC privileged dependency

- [deps.py](backend/app/core/deps.py) contains:
  - `get_authorized_db()`
  - `require_privileged_db()`
- Existing `get_current_user()` continues to enforce active user, JWT, MFA claim/state, and privileged RBAC before these dependencies open a privileged pool session.

The privileged dependency is not yet used consistently across every cross-estate endpoint.

### 3.4 Audit v2 model and migration

- [022_audit_chain_v2.py](backend/alembic/versions/022_audit_chain_v2.py) adds:
  - `audit_chain_heads`
  - `hash_version`
  - `chain_scope`
  - `chain_scope_id`
- [audit.py model](backend/app/models/audit.py) includes `AuditChainHead` and v2 metadata fields.
- [audit service](backend/app/services/audit.py) has a versioned SHA-256 canonicalization function.
- The service attempts per-estate/global chain-head locking and in-transaction audit/head updates.

### 3.5 Alembic reconciliation

- [020 merge migration](backend/alembic/versions/020_merge_019_security_heads.py) joins:
  - `019_audit_log_missing_columns`
  - `019_supabase_lockdown`
- [021 role migration](backend/alembic/versions/021_role_based_rls.py) replaces GUC-bypass policies with PostgreSQL role checks.
- [022 audit chain migration](backend/alembic/versions/022_audit_chain_v2.py) adds audit v2 metadata.
- Read-only Alembic inspection reports one final head: `022_audit_chain_v2`.

### 3.6 Test isolation and coverage

- Test code requires `TEST_DATABASE_URL` rather than falling back to `DATABASE_URL` or SQLite.
- CI/CD test work installs and creates `estate_test_runner` before coverage runs.
- Coverage gates in the backend configuration and workflows are set to 80%.
- Visitor decision code uses `SELECT ... FOR UPDATE`.
- Legacy refresh-token MFA claims now require an explicit `mfa_verified` claim for privileged refreshes.

## 4. Critical remaining work

### 4.1 PostgreSQL role migration safety

In [021_role_based_rls.py](backend/alembic/versions/021_role_based_rls.py):

- The migration creates NOLOGIN roles directly.
- The migration account must have `CREATEROLE` or the roles must already exist.
- Login provisioning in `database/init/01_init.sh` is only suitable for the local initial database volume.
- External/Supabase DBA provisioning is not implemented or verified.
- The migration grants ordinary and privileged roles broad table/sequence permissions; RLS remains responsible for row filtering.
- The migration account and login role memberships must be verified against real PostgreSQL, not only unit tests.

Required next tasks:

1. Create an idempotent external DBA provisioning script with no passwords.
2. Verify existing roles and memberships before grants.
3. Verify ordinary login cannot become or access `estate_superadmin_role`.
4. Verify privileged login cannot obtain SUPERUSER or BYPASSRLS.
5. Add an Alembic role-verification assertion or migration preflight.

### 4.2 RLS policy application

The role migration replaces GUC bypass policies, but it is not proof that every application table uses the corrected policy.

Review and test:

- Every table in `_RLS_TABLES`.
- `USING` and `WITH CHECK` independently.
- NULL estate records.
- Table owner/force-RLS behavior.
- Ordinary role SELECT/INSERT/UPDATE/DELETE.
- Privileged role cross-estate access.
- Audit-log table isolation.
- Direct GUC `SET` attempts.
- `SET LOCAL ROLE estate_app_login` and `SET LOCAL ROLE estate_superadmin_login` behavior.
- Pool/transaction reuse.

### 4.3 Privileged endpoint wiring

`get_authorized_db()` and `require_privileged_db()` exist, but endpoint usage is incomplete.

Required next tasks:

- Identify each explicitly cross-estate endpoint.
- Use the privileged dependency only after MFA/RBAC verification.
- Use ordinary `get_db()` for normal estate-scoped endpoints.
- Add route tests proving an ordinary role cannot select the privileged pool.
- Test missing `SUPERADMIN_DATABASE_URL` behavior.
- Ensure privileged sessions are never cached or shared with another request.

Likely review candidates:

- [admin.py](backend/app/api/v1/endpoints/admin.py)
- [audit.py](backend/app/api/v1/endpoints/audit.py)
- [estates.py](backend/app/api/v1/endpoints/estates.py)
- Other endpoints where `is_superadmin()` changes query scope.

### 4.4 Audit chain concurrency

The v2 service is partial and requires correction/review.

Findings:

- Chain-head locking uses `SELECT ... FOR UPDATE` in PostgreSQL.
- Audit ID allocation uses `pg_get_serial_sequence()` and a SQLite fallback.
- Chain-head and audit-row updates occur in the caller transaction.
- `log_safe()` swallows audit failures, which may be unacceptable for security-critical audit events.
- Existing verification API currently filters `entry_hash IS NOT NULL` before calling v2 verification.
- Legacy missing-hash rows may therefore be omitted rather than classified.
- Existing v1 hash chains are not migrated or rewritten.
- Concurrent writes must be tested against real PostgreSQL.
- The chain canonicalization fields are complete in the v2 function but tests/golden vectors are missing.

Required work:

1. Decide whether `log_safe()` is allowed to fail silently for each event type.
2. Add explicit error classification and metrics/logging.
3. Include legacy rows in verification output and classify them as legacy.
4. Add v2 golden-vector tests.
5. Add tamper tests for every canonicalized field.
6. Test concurrent writes to one estate and to different estates.
7. Test transaction rollback: audit row and chain head must roll back together.
8. Verify chain-head/latest-audit-id consistency after commit and rollback.

### 4.5 Audit migration 022

Review [022_audit_chain_v2.py](backend/alembic/versions/022_audit_chain_v2.py):

- The migration is PostgreSQL-only; document whether that is acceptable.
- `batch_alter_table()` and `create_index()` should inspect existing columns/indexes before DDL.
- Legacy rows must remain untouched.
- Existing v1 audit hashes must remain untouched.
- The migration must not silently backfill fabricated v2 hashes.
- The migration downgrade is intentionally forward-only.
- Add migration tests for already-existing metadata/columns/indexes.

### 4.6 Existing 019 migrations

Do not rewrite existing 019 revision identifiers.

Review separately:

- [019_audit_log_missing_columns.py](backend/alembic/versions/019_audit_log_missing_columns.py)
- [019_supabase_lockdown.py](backend/alembic/versions/019_supabase_lockdown.py)
- [018_harden_rls_fail_closed.py](backend/alembic/versions/018_harden_rls_fail_closed.py)

Remaining concerns:

- Audit 019 duplicate column ownership.
- Supabase downgrade behavior.
- Existing privilege/default/search-path restoration.
- GUC helper removal timing.
- Existing database stamps at either 019 revision.
- Postgres-only SQL behavior.

### 4.7 Migration graph

Read-only Alembic inspection now reports:

```text
022_audit_chain_v2 (head)
021_role_based_rls
020_merge_019_security_heads
019_audit_log_missing_columns
019_supabase_lockdown
018_harden_rls_fail_closed
```

Do not run database migrations against any real database.

Before deployment testing:

1. Confirm the migration graph from the final reviewed source tree.
2. Build genuinely disposable PostgreSQL schemas for 018, audit 019, Supabase 019, fresh, and merge states.
3. Apply 020, 021, and 022 through Alembic on disposable databases.
4. Confirm exactly one final head.
5. Test both upgrade and documented forward-only downgrade behavior.
6. Do not use manual Alembic stamps as proof of real schema state.

### 4.8 Deployment workflow

[cd.yml](.github/workflows/cd.yml) still requires separate changes:

- Protected GitHub production environment.
- Required release reviewers.
- Migration before readiness/application replacement, or a clearly controlled in-place migration phase.
- Database backup/precondition.
- Exact image SHA verification.
- Migration failure stops deployment.
- Container rollback is not presented as database rollback.
- No automatic unsafe downgrade.
- Notifications distinguish deploy failure from notification failure.

Do not modify GitHub secrets or repository settings.

## 5. Existing unstaged files needing review

The following files contain partial remediation and must be included only after review:

- `.env.example`
- `backend/.env.example`
- `backend/alembic/env.py`
- `backend/app/api/v1/endpoints/audit.py`
- `backend/app/api/v1/endpoints/auth.py`
- `backend/app/api/v1/endpoints/visitor.py`
- `backend/app/core/config.py`
- `backend/app/core/deps.py`
- `backend/app/core/security.py`
- `backend/app/db/session.py`
- `backend/app/models/__init__.py`
- `backend/app/models/audit.py`
- `backend/app/services/audit.py`
- `backend/tests/conftest.py`
- `backend/tests/test_admin_and_rls.py`
- `backend/tests/test_rls_token_scope.py`
- `backend/tests/test_test_database_guard.py`
- `backend/tests/test_visitor_approval.py`
- `database/init/01_init.sh`
- `docker-compose.yml`
- `.github/workflows/ci.yml`
- `.github/workflows/cd.yml`
- coverage and audit-script files

## 6. New files requiring review

- `backend/alembic/versions/020_merge_019_security_heads.py`
- `backend/alembic/versions/021_role_based_rls.py`
- `backend/alembic/versions/022_audit_chain_v2.py`
- `backend/tests/test_refresh_mfa_claims.py`
- `database/test-init/01_create_test_runner.sh`

The malformed activation filename must not be added to Git.

## 7. Static verification status

Verified during partial implementation:

- Alembic graph currently reports one final head.
- Migration files parse as Python.
- No database migration was executed.
- No database connection was authorized.
- No Git commit, merge completion, push, or deployment was performed.

Not yet verified:

- Full Python syntax/test suite.
- Ruff/Flake8 on the entire repository.
- Mypy.
- Frontend tests/build.
- PostgreSQL RLS behavior.
- SQLAlchemy pool isolation.
- Audit chain concurrency.
- Migration upgrade/downgrade behavior.
- Existing audit-data preservation.
- 80% actual coverage percentage.
- Workflow execution.
- Production deployment readiness.

## 7A. Final static verification performed

- 14 database-independent unit tests passed: test database guard, MFA refresh claims, and RLS token scope.
- Targeted Flake8 checks passed for the core changed security, audit, session, and migration files.
- Python compileall passed for `app/` and `tests/`.
- Compose and workflow YAML parsed successfully.
- Alembic read-only inspection reports one final head: `022_audit_chain_v2`.
- `git diff --check` passed.

The following remain unverified until a separately approved disposable PostgreSQL database is available:
- PostgreSQL RLS role behavior and direct GUC bypass attempts.
- Ordinary and privileged pool isolation.
- Audit chain concurrency and rollback.
- Migration upgrades/downgrades from 018 and both 019 states.
- Full backend suite and 80% coverage.

## 8. Commands for the next developer

PowerShell, read-only first:

```powershell
Set-Location "C:\Users\Administrator\Documents\GitHub\Estate-Manager-254"
git status --short --branch
git diff --stat
git diff --name-status
git diff --check

Set-Location "C:\Users\Administrator\Documents\GitHub\Estate-Manager-254\backend"
& "C:\Users\Administrator\Documents\GitHub\Estate-Manager-254\.venv-fullbuild\Scripts\python.exe" -m alembic heads
& "C:\Users\Administrator\Documents\GitHub\Estate-Manager-254\.venv-fullbuild\Scripts\python.exe" -m alembic history --verbose
```

Static Python checks may be run only after the current diff is reviewed:

```powershell
Set-Location "C:\Users\Administrator\Documents\GitHub\Estate-Manager-254\backend"
& "C:\Users\Administrator\Documents\GitHub\Estate-Manager-254\.venv-fullbuild\Scripts\python.exe" -m compileall app tests
& "C:\Users\Administrator\Documents\GitHub\Estate-Manager-254\.venv-fullbuild\Scripts\python.exe" -m flake8 app tests --max-line-length=100
```

Do not add `alembic upgrade`, `alembic downgrade`, Docker volume reset, or database test commands until a disposable database is independently identified and approved.

## 9. External approvals required

The next developer must wait for separate authorization for:

- PostgreSQL role provisioning.
- `SUPERADMIN_DATABASE_URL` configuration.
- Disposable PostgreSQL database integration tests.
- Migration execution.
- Migration downgrade policy.
- GitHub protected environment configuration.
- GitHub secret configuration.
- Commit, merge completion, push, release, or deployment.

## 10. Completion gate

Do not report the work complete until:

- Ordinary role GUC bypass attempts fail.
- Privileged role membership and MFA/RBAC gates pass.
- Per-estate/global audit chains pass real PostgreSQL concurrency tests.
- Legacy audit records are classified without rewriting hashes.
- Both existing 019 revision IDs remain identifiable.
- 020, 021, and 022 pass genuine disposable-schema migration tests.
- Exactly one final Alembic head is retained.
- Full suite and 80% coverage evidence exists.
- Deployment migration and rollback safeguards are approved.

The current partial implementation is a handoff state, not a production-ready implementation.
