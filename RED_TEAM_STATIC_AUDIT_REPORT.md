# Red-Team Static Security Audit — Estate Manager 254

**Auditor:** Red-team adversarial review (read-only, static analysis)  
**Date:** 2026-09-20  
**Scope:** `backend/`, `frontend/`, `mobile/`, root configuration & deployment artifacts  
**Commit reviewed:** `489e844e` (remediation/verify-complete)  
**Classification:** Internal / Confidential  

---

## Executive Summary

The Estate Manager 254 monorepo demonstrates **partial security maturity**: strong foundations in places (RS256 JWT signing, MFA enforcement for privileged roles, JTI-based refresh-token rotation) but **critical gaps** in session lifecycle management, authorization enforcement consistency, and client-side token handling.

The most severe issues are: (1) incomplete logout that leaves 7-day refresh tokens valid, (2) an Excel import endpoint with **no server-side role check** despite documentation claiming otherwise, (3) a broken `verify_permission` helper used by finance/AI endpoints, and (4) JWT private-key material present in the working tree that the config auto-loads.

**Risk rating: HIGH** — exploitable by any authenticated low-privilege user, or by anyone with filesystem/read-only-git access to key material.

### Key Discrepancies with Prior Audit

The existing `AUTHORIZATION_AUDIT.md` and `SECRETS_ROTATION_CHECKLIST.md` documents **do not match the actual code** in several critical ways:

1. **Excel endpoints**: Audit claims `require_roles("admin", "superadmin")` is enforced — **it is not**. The audit doc lists this as ✅.
2. **`verify_permission`**: Audit does not mention that this helper (used by finance.py + ai_estategpt.py) reads from `user.permissions` which **does not exist** on the `User` model — all checks silently return 403.
3. **Rate limiter**: Audit claims `limiter.init_app(app)` is called — **it is not** (grep confirms zero `init_app` calls in the entire codebase).
4. **Frontend middleware**: Audit's `client.ts` review claims cookies are used — the frontend actually reads from `sessionStorage`.
5. **Password reset token**: Not mentioned in the prior audit as a token-confusion risk.

---

### Section 1 — Authentication & Tokens

#### F-01 · CRITICAL — Logout does not invalidate refresh tokens

| Field | Detail |
|---|---|
| **Affected** | `backend/app/api/v1/endpoints/auth.py:409-453` |
| **OWASP** | A07:2021, API2:2023 — Broken User Authentication |

**Exploit scenario:** An attacker obtains a user's refresh token (7-day expiry) via XSS, compromised device, or network sniffing. The user logs out. The `/auth/logout` endpoint calls `blacklist_token(token, expires_in)` (line 438) which blacklists only the access token string in Redis. The refresh token is never invalidated — its JTI is not blacklisted, `revoke_user_sessions` is never called. The attacker calls `POST /auth/refresh` with the stolen refresh token and receives a **brand-new valid access token**, completely bypassing logout.

**Root cause:** The handler never extracts the refresh token, never blacklists its JTI, and never calls `revoke_user_sessions`.

**Remediation:** Accept a `refresh_token` in the logout request body, decode and blacklist its JTI. Add `POST /logout/all` that calls `revoke_user_sessions(user_id)`.

---

#### F-02 · CRITICAL — Password-reset token is a valid access token

| Field | Detail |
|---|---|
| **Affected** | `password_reset.py:53`, `deps.py:26` |
| **OWASP** | A07:2021, API2:2023 |

**Exploit scenario:** `/forgot-password` creates a token using `create_access_token()` (line 53) — a JWT with `type="access"`, `permissions=[]`. Because `get_current_user` never validates the `type` claim, this reset token can authenticate to any endpoint protected only by `get_current_user`. An attacker who intercepts a reset URL from logs or email can use the JWT for API access.

**Remediation:** Create a dedicated `create_password_reset_token()` with `type="password_reset"`. Add `type` assertion in `get_current_user`:
```python
#### F-03 · HIGH — `.env.development.example` defaults to HS256

| Field | Detail |
|---|---|
| **Affected** | `.env.development.example:23` |
| **OWASP** | A02:2021 — Cryptographic Failures |

**Exploit scenario:** The dev template sets `JWT_ALGORITHM=HS256` while production uses `RS256`. The code currently ignores `JWT_SECRET_KEY` (uses `JWT_PRIVATE_KEY` for RS256), but if refactored to HS256, the well-known placeholder `CHANGE_ME_jwt_secret_key_min_32_chars` would allow trivial JWT forgery. The `JWT_SECRET_KEY` is validated at startup (config.py:173) but never used for RS256 signing.

**Remediation:** Change `.env.development.example` to `JWT_ALGORITHM=RS256`. Add runtime assertion:
```python
if settings.JWT_ALGORITHM not in ("RS256","RS384","RS512","ES256","ES384","ES512"):
    raise RuntimeError(f"Insecure JWT_ALGORITHM '{settings.JWT_ALGORITHM}'")
```

---

#### F-04 · HIGH — Stale authorization: `require_permissions` reads JWT claims

| Field | Detail |
|---|---|
| **Affected** | `backend/app/core/deps.py:130-186` |
| **OWASP** | API1:2023, API6:2023 |

**Exploit scenario:** `require_permissions("payments:manage")` decodes the JWT and checks `payload.get("permissions", [])`. These are embedded at login and stale for the full 30-minute token lifetime. If an admin is demoted, their JWT retains all permissions until expiry. In contrast, `require_roles` (deps.py:189) queries the DB via `user.roles` — so role revocation is immediate but permission revocation is delayed.

**Remediation:** Replace JWT-based check with DB-backed query:
```python
user_service = UserService(db)
user_permissions = await user_service.get_user_permissions(current_user.id)
missing = [p for p in required_permissions if p not in user_permissions]
if missing: raise HTTPException(403, detail=f"Missing: {', '.join(missing)}")
```

---

#### F-05 · MEDIUM — MFA enforcement trusts JWT `mfa_auth` claim

| Field | Detail |
|---|---|
| **Affected** | `backend/app/core/deps.py:113-125` |
| **OWASP** | API2:2023 |

**Exploit scenario:** `get_current_user` checks `payload.get("mfa_auth", False)` from the JWT for privileged roles. If the JWT signing key is compromised (see F-06), an attacker forges a token with `mfa_auth=True` and bypasses MFA for all privileged roles.

**Remediation:** Maintain a server-side MFA session store in Redis keyed by `jti`, set during MFA verification, and check it in `get_current_user` instead of relying on the JWT claim.

---

### Section 2 — Key Material & Secrets

#### F-06 · CRITICAL — JWT private key auto-loaded from working directory

| Field | Detail |
|---|---|
| **Affected** | `backend/app/core/config.py:243-253`, `backend/jwt_private.key`, `backend/certs/*.pem` |
| **OWASP** | A02:2021 — Cryptographic Failures |

**Exploit scenario:** The RSA private key used to sign all JWTs exists as a plaintext `.key` and `.pem` file in the working directory. The configuration **automatically loads** the key from well-known file locations (`jwt_private.key`, `certs/private_key.pem`, etc.). While these files are in `.gitignore`, they exist in the working tree. Anyone with filesystem access (CI runners, Docker build contexts, shared machines) can read the private key and **forge arbitrary RS256 JWTs** with any claims (`mfa_auth=True`, `permissions=["*:all"]`, `roles=["superadmin"]`).

The `GIT_HISTORY_SECRET_SCAN.md` confirms key files were never committed, but the critical risk is their **presence and auto-loading** — if accidentally added to a Docker build context or `git add`ed, the keys would be committed.

**Remediation:**
1. **Immediately rotate** the RSA key pair — generate new keys, invalidate all existing JWTs.
2. Remove key files: `rm backend/jwt_private.key backend/certs/*.pem`
3. In `config.py`, **remove** auto-discovery from well-known paths. Require `JWT_PRIVATE_KEY` as an environment variable (PEM content) in production.
4. Add `kid` (Key ID) support to JWTs for future key rotation without session invalidation.

---

#### F-07 · HIGH — Historical `.env.development` committed to git

| Field | Detail |
|---|---|
| **Affected** | Git history (commit `02a496e`, removed in `bcee7ab`); documented in `SECRETS_ROTATION_CHECKLIST.md` |
| **OWASP** | A07:2021 |

**Exploit scenario:** The `SECRETS_ROTATION_CHECKLIST.md` (line 10) confirms `.env.development` was committed in commit `02a496e` and contained real-looking credentials:
- `POSTGRES_PASSWORD=estate_password`
- `JWT_SECRET_KEY=dev-jwt-secret-key-do-not-use-in-production`
- `OPENAI_API_KEY=dev-openai-key`
- `MINIO_ROOT_PASSWORD=minioadmin123`
- `QUICKBOOKS_CLIENT_SECRET=dev-client-secret`

The file was removed from tracking, but values **remain in git history**. Anyone with a clone can recover them via `git show 02a496e:.env.development`. The checklist notes these "appear to be placeholder strings" but `estate_password`, `minioadmin123` are common default values used in shared dev environments.

**Remediation:**
1. **Immediately**: `git-filter-repo --path .env.development --invert-path` from a fresh mirror clone.
2. Rotate every credential listed (treat as compromised until proven otherwise).
3. Add `trufflehog`/`gitleaks` CI gate on every PR.

---

### Section 3 — Authorization / RBAC

#### F-08 · CRITICAL — Excel import endpoint has NO role-based authorization

| Field | Detail |
|---|---|
| **Affected** | `backend/app/api/v1/endpoints/excel.py:41-68` (all three endpoints) |
| **OWASP** | API1:2023, API6:2023 |

**Exploit scenario:** Any authenticated user — including a regular member with no special permissions — can call `POST /api/v1/excel/import` to bulk-create **members, properties, and financial contributions** with arbitrary data. The endpoint depends only on `get_current_user` (lines 44, 53, 65) with **no** `require_roles` or `require_permissions` check.

This directly contradicts `AUTHORIZATION_AUDIT.md` (line 166), which claims:
> Excel (`/excel/`) → Import/export → ✅ `require_roles("admin", "superadmin")` → ✅

The audit documentation is **false** — the code does not enforce this. The `TabularImportWriter` (import_writers.py:70-194) creates `User` records (with password hashes), `Member` records (with ID numbers, KRA PINs, emergency contacts), `Property`/`Plot` records, and `Contribution` records — all from attacker-controlled Excel data.

**Remediation:**
```python
from app.core.deps import get_current_user, require_roles

@router.post("/import", response_model=dict[str, Any])
async def import_tabular_file(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _: List[str] = Depends(require_roles("admin", "superadmin")),
) -> Any:
    ...
```
Apply the same fix to `/validate` and `/preview` endpoints.

---

#### F-09 · MEDIUM — `verify_permission` helper is broken (silent fail-closed)

| Field | Detail |
|---|---|
| **Affected** | `backend/app/core/security.py:327-343` (used by `finance.py`, `ai_estategpt.py`) |
| **OWASP** | N/A — broken authz (false sense of security) |

**Exploit scenario:** The `verify_permission` function reads `getattr(user, "permissions", [])` — but the `User` model (`models/user.py`) has **no `permissions` attribute**. Permissions are stored on the `Role` model, not `User`. So `getattr(user, "permissions", [])` always returns `[]`, and the function **always raises 403 Forbidden**.

This function is used by:
- `finance.py` — all 12+ endpoints (`finance:write`, `finance:read`, `finance:reconcile`)
- `ai_estategpt.py` — all 4 endpoints (`ai:findings`, `ai:write`, `admin`)

**All finance and AI endpoints are effectively inaccessible** — the authz check always fails. This is **fail-closed** (secure by accident), but:
1. The `AUTHORIZATION_AUDIT.md` falsely reports these as secured ✅
2. The `db` parameter is accepted but never used — the function *could* have queried the DB but doesn't
3. The `is_superuser` check (security.py:335) reads `getattr(user, "is_superuser", False)` which also doesn't exist on the User model

**Remediation:** Fix `verify_permission` to query permissions from the DB, OR replace all usages with the working `require_permissions` dependency from `deps.py`.

---

#### F-10 · MEDIUM — IDOR via `estate_id` query-param override

| Field | Detail |
|---|---|
| **Affected** | `backend/app/core/deps.py:347-366`, used in `members.py:96` |
| **OWASP** | API1:2023 — Broken Object Level Authorization |

**Exploit scenario:** `get_request_estate_id` allows an authenticated user to pass `?estate_id=N` as a query parameter. The function returns the query-param value **without verifying** that the user belongs to estate N. This is used in `GET /members` (members.py:96), allowing any user with `members:read` permission to enumerate `?estate_id=1,2,3...` and list all members across all estates — horizontal privilege escalation across tenant boundaries.

**Remediation:** Only allow `estate_id` override for privileged roles (admin/superadmin/finance). Non-privileged users must always be scoped to their own estate (from the user's `member` relationship).

---

### Section 4 — Payment & Financial Integrity

#### F-11 · HIGH — M-PESA callback endpoint has no rate limiting

| Field | Detail |
|---|---|
| **Affected** | `backend/app/api/v1/endpoints/payments.py:55-84` |
| **OWASP** | API7:2023 — Unrestricted Resource Consumption |

**Exploit scenario:** The `/mpesa/callback` endpoint is public (no JWT) and has no `@limiter.limit()` decorator. While the handler validates CheckoutRequestID existence and amount (positive security), an attacker can flood the endpoint with requests, each triggering DB queries and Python processing — a DoS vector against a payment webhook that could interfere with legitimate payment processing.

**Positive note:** The callback handler does implement idempotency via pending-status checks (mpesa_payment.py:148-155) and amount validation (mpesa_payment.py:157-170), preventing payment fraud via callback forgery or double-processing.

**Remediation:**
```python
@router.post("/mpesa/callback")
@limiter.limit("60/minute")
async def mpesa_callback(request: Request, db: AsyncSession = Depends(get_db)):
    ...
```
Also implement IP allowlisting for Safaricom's published callback IPs.

---

### Section 5 — Input Handling & Injection

#### F-12 · LOW — No SQL injection found (verified positive)

| Field | Detail |
|---|---|
| **Assessment** | `backend/app/main.py:157` uses `text("SELECT 1")` — safe (no user input) |
| **OWASP** | A03:2021 |

All SQLAlchemy queries in repositories (`finance.py`, `member.py`, `base.py`) use parameterized query builders (`select().where()`). No raw SQL interpolation with user input was found. No SQL injection vulnerabilities identified.

---

### Section 6 — Frontend & Client Security

#### F-13 · HIGH — Frontend CSP allows `unsafe-inline` and `unsafe-eval`

| Field | Detail |
|---|---|
| **Affected** | `frontend/src/middleware.ts:98-112` |
| **OWASP** | A03:2021 — XSS amplification |

**Exploit scenario:** The CSP header includes `script-src 'self' 'unsafe-inline' 'unsafe-eval'`. This allows inline `<script>` execution and dynamic code execution (`eval()`, `Function()`). Combined with JWT storage in `sessionStorage` (F-14), any XSS vector results in immediate token theft.

**Remediation:**
```
script-src 'self';  /* Remove 'unsafe-inline' and 'unsafe-eval' */
```

---

#### F-14 · HIGH — Frontend stores JWT in `sessionStorage` (XSS-exposed)

| Field | Detail |
|---|---|
| **Affected** | `frontend/src/lib/api/client.ts:32`, `frontend/src/store/authStore.ts:145` |
| **OWASP** | A07:2021 |

**Exploit scenario:** The API client reads tokens from `sessionStorage` and sends `Authorization: Bearer ${tokens.accessToken}`. While the backend sets `HttpOnly` cookies, the **frontend ignores them** for API calls and uses `sessionStorage` instead. `sessionStorage` is accessible via JavaScript — any XSS can read the JWT. The `HttpOnly` cookies provide no protection when unused.

**Remediation:**
1. Modify API client to use `credentials: 'include'` instead of reading from `sessionStorage`:
```typescript
const response = await fetch(url.toString(), { ...options, credentials: 'include' });
```
2. Fix middleware cookie name from `auth_token` to `access_token` to match backend.

---

#### F-15 · MEDIUM — CORS allows all methods and headers

| Field | Detail |
|---|---|
| **Affected** | `backend/app/core/middleware.py:176-182` |
| **OWASP** | API8:2023 |

CORS is configured with `allow_methods=["*"]` and `allow_headers=["*"]` with `allow_credentials=True`. While `BACKEND_CORS_ORIGINS` defaults to localhost, there is **no validator** preventing `["*"]` in production. A misconfigured origin list would allow any website to make authenticated cross-origin requests.

**Remediation:** Add a Pydantic validator that rejects `"*"` in `BACKEND_CORS_ORIGINS` when `allow_credentials=True`. Restrict methods to `["GET","POST","PUT","PATCH","DELETE"]` and headers to `["Authorization","Content-Type","X-CSRF-Token"]`.

---

#### F-16 · MEDIUM — Rate limiter not initialized; in-memory storage

| Field | Detail |
|---|---|
| **Affected** | `backend/app/core/middleware.py:135`, `backend/app/api/v1/endpoints/auth.py:57` |
| **OWASP** | API7:2023 |

**Exploit scenario:** SlowAPI's `Limiter` is instantiated with **no `storage_uri`** (defaults to in-memory). Additionally, `init_app()` is **never called** on either limiter instance (grep confirms zero `init_app` calls in the entire codebase). Two **separate** instances exist — one in `middleware.py`, one in `auth.py` — with no shared state. In multi-worker deployments, each worker has its own counter, allowing rate limit bypass.

**Remediation:**
```python
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=str(settings.REDIS_URL),
)
app.state.limiter = limiter
limiter.init_app(app)  # Properly initialize
```
Remove the duplicate limiter in `auth.py`. Configure Redis storage for cross-worker consistency.

---

### Section 7 — Mobile Client Security

#### F-17 · MEDIUM — Mobile app stores JWT in unencrypted AsyncStorage

| Field | Detail |
|---|---|
| **Affected** | `mobile/src/services/storage.ts:17-18` |
| **OWASP** | A02:2021 — Cryptographic Failures |

**Exploit scenario:** The mobile app stores the JWT access token in `@react-native-async-storage/async-storage`, a plaintext key-value store. On a rooted Android or jailbroken iOS device, the token is trivially readable at `/data/data/.../AsyncStorage`.

**Remediation:** Replace with `expo-secure-storage`:
```typescript
import * as SecureStore from 'expo-secure-storage';
await SecureStore.setItemAsync('authToken', token, {
  keychainAccessible: SecureStore.WHEN_UNLOCKED,
});
```
Use `AsyncStorage` only for non-sensitive cache data.

---

### Section 8 — Data Protection & Compliance

#### F-18 · LOW — Audit log model allows nullable fields

| Field | Detail |
|---|---|
| **Affected** | `backend/app/models/audit.py:13-38` |
| **Regulation** | Kenya DPA §23 |

The `AuditLog` model allows `user_id`, `ip_address`, and `request_id` to be nullable. Audit records can be created without a user ID or IP address — insufficient for forensic accountability. No immutable/append-only constraint or hash-chaining is implemented.

**Remediation:** Add NOT NULL constraints, database-level insert-only policies, and hash-chaining for tamper evidence.

---

### Section 9 — Dependencies

#### F-19 · LOW — `ecdsa==0.19.2` timing side-channel (accepted, re-validated)

| Field | Detail |
|---|---|
| **Affected** | `SECURITY.md:113-131`, `ecdsa==0.19.2` via `python-jose==3.5.0` |

**Assessment:** Validated and holds. `JWT_ALGORITHM="RS256"` for all signing. `decode_token` uses `algorithms=["RS256"]`. No ECDSA code path reachable. Proceed with pyjwt+cryptography migration (target: 2026-11-01).

---

#### F-20 · LOW — `psycopg2-binary` unnecessary dependency

| Field | Detail |
|---|---|
| **Affected** | `backend/requirements.txt:14` |

`psycopg2-binary>=2.9.0` declared but app uses `asyncpg` for async PostgreSQL. No sync PostgreSQL access at runtime. Remove from requirements.

---

### Section 10 — Client-Side Security

#### F-21 · MEDIUM — Frontend derives RBAC role from JWT client-side

| Field | Detail |
|---|---|
| **Affected** | `frontend/src/store/authStore.ts:70-81` |

The frontend's `deriveRole()` infers role from JWT `permissions` purely client-side. A user could modify `deriveRole` or inspect the JWT to display admin UI components. The backend enforces RBAC independently, but client-side derivation normalizes trusting client-derived roles.

**Remediation:** Read the `role` claim from the JWT for UI display only. Never use client-side role for access decisions.

---

## Acceptance Criteria Status

| Original Concern | Status | Evidence |
|---|---|---|
| JWT signing uses RS256 | ✅ Validated | `security.py:140,175,202`; `config.py:335` |
| Algorithm-confusion mitigated | ✅ Validated | `decode_token` uses `algorithms=["RS256"]` (security.py:220) |
| Refresh-token rotation (RTR) | ✅ Validated | `auth.py:335-347` — JTI blacklisted on use; reuse triggers revocation |
| MFA for privileged roles | ✅ Validated | `deps.py:113-125`; `auth.py:161-190` |
| M-PESA callback amount validation | ✅ Validated | `mpesa_payment.py:148-170` |
| No SQL injection | ✅ Validated | All queries use parameterized builders (F-12) |
| Logout invalidates session | ❌ **FAILS** | F-01 — refresh token not invalidated |
| Excel import authorization | ❌ **FAILS** | F-08 — no role check (audit doc claims ✅) |
| Rate limiter initialized | ❌ **FAILS** | F-16 — zero `init_app()` calls in codebase |
| CORS production-safe | ⚠️ Conditional | F-15 — validator missing, allows `*` |

---

## Unverified Areas (Require Runtime Testing)

1. **Redis auth/security** — Token blacklist stores full JWT strings in Redis (`token_blacklist.py:41`). Requires runtime check of Redis AUTH/TLS configuration.
2. **Safaricom callback IP allowlisting** — Cannot verify IP filtering without network inspection.
3. **CSRF risk with `credentials: 'include'`** — If frontend switches to cookie-based auth (recommended in F-14), CSRF protection must be added. Current `verify_csrf` (security.py:309) is a no-op.
4. **Multi-worker rate limit bypass** — Requires runtime test with multiple gunicorn workers.
5. **Git history full secret scan** — Should run `gitleaks detect --source .` and `trufflehog git file://.` to scan full history.

---

## Immediate Action Items

| Priority | Action | Estimated Time |
|---|---|---|
| **CRITICAL** | Rotate JWT signing key pair, remove key files from working dir | 2 hours |
| **CRITICAL** | Fix Excel import authorization — add `require_roles` | 30 min |
| **CRITICAL** | Fix logout — invalidate refresh token JTI | 2 hours |
| **HIGH** | Fix password-reset token type confusion — add `type` validation in `get_current_user` | 2 hours |
| **HIGH** | Fix `.env.development.example` — change HS256 to RS256 | 5 min |
| **HIGH** | Fix `require_permissions` — query DB instead of JWT claims | 3 hours |
| **HIGH** | Fix frontend CSP — remove `unsafe-inline`/`unsafe-eval` | 1 hour |
| **HIGH** | Fix frontend token storage — use `credentials: 'include'` | 2 hours |
| **HIGH** | Initialize rate limiter — `limiter.init_app(app)` + Redis storage | 2 hours |
| **MEDIUM** | Fix `verify_permission` — query DB or replace with `require_permissions` | 3 hours |
| **MEDIUM** | Add IDOR protection — validate `estate_id` against user's estate | 2 hours |
| **MEDIUM** | Add IP allowlisting for M-PESA callback | 1 hour |
| **MEDIUM** | Migrate mobile token storage to `expo-secure-storage` | 3 hours |

---

*End of report. This is a static, read-only analysis. All findings should be verified at runtime before remediation.*

---

---