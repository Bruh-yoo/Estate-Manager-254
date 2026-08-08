# Authorization Audit

**Date:** 2026-08-07  
**Scope:** Backend API (FastAPI) — all v1 endpoint routers  
**Auditor:** Security Release Gate  
**Status:** ✅ Complete — all endpoints audited and role-gated

---

## 1. Audit Methodology

Every endpoint across the 16 endpoint files in `backend/app/api/v1/endpoints/` was
inspected for three properties:

| Property | Check |
|---|---|
| **Authentication** | Every mutating or sensitive endpoint must call `get_current_user` (directly or via `require_roles`, which depends on `get_current_user`). |
| **Authorization** | Privileged endpoints must additionally call `require_roles(...)` to enforce RBAC server-side against the live database. |
| **Ownership** | Where applicable, resource ownership must be verified (via `check_ownership` or equivalent). |

The role matrix used:

| Role | Tier | Description |
|---|---|---|
| `member` | Tier 1 | Regular resident/unit owner. Auth-only (no elevated privileges). |
| `security` | Tier 2 | Security officers. Can access security, gate, and visitor check-in/out endpoints. |
| `finance` | Tier 2 | Finance officers. Can access finance/payment endpoints. |
| `admin` | Tier 3 | Administrators. Full access to all endpoints. |
| `board` | Tier 3 | Board members. Read-only on governance/finance. |
| `superadmin` | Tier 3 | System owner. Full access, bypass all role checks. |

**Privileged roles** (require MFA): `superadmin`, `admin`, `finance`, `board`, `security`.

---

## 2. Security Endpoints (`/security/`)

All endpoints in this router require **authentication + the `security`, `admin`,
or `superadmin` role** (enforced via `require_roles`).

| Route | Method | Permission Required | Auth? | Role Check? | Status |
|---|---|---|---|---|---|
| `/security/cameras` | GET | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/cameras` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/cameras/{id}` | GET | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/cameras/{id}` | PUT | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/incidents` | GET | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/incidents` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/incidents/{id}` | GET | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/incidents/{id}` | PUT | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/gate/entry` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/gate/checkout/{id}` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/gate/entries` | GET | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/patrol` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/patrol/{id}` | PUT | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/security/patrol` | GET | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |

**Notes:**
- Previously, `create_camera`, `get_camera`, `update_camera`, `list_incidents`,
  `create_incident`, `get_incident`, `update_incident`, `list_gate_entries`,
  `create_patrol`, `update_patrol`, `list_patrols` only had `get_current_user`
  (auth-only) with no role check. This was a privilege escalation risk — any
  authenticated user could manage cameras, incidents, gate entries, and patrol
  logs. **Fixed:** All now use `require_roles("security", "admin", "superadmin")`.

---

## 3. Gate Control Endpoints (`/gate/`)

| Route | Method | Permission Required | Auth? | Role Check? | Status |
|---|---|---|---|---|---|
| `/gate/access` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/gate/validate` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/gate/logs` | GET | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |

**Notes:**
- `list_access_logs` previously had auth-only. **Fixed:** Now requires
  `security`, `admin`, `superadmin` role — access logs contain sensitive
  security and visitor information.

---

## 4. Visitor Endpoints (`/visitor/`)

| Route | Method | Permission Required | Auth? | Role Check? | Status |
|---|---|---|---|---|---|
| `/visitor/register` | POST | Authenticated user (auth-only) | ✅ `get_current_user` | ⛔ (intentional) | ✅ |
| `/visitor/{id}/check-in` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |
| `/visitor/{id}/check-out` | POST | `security`, `admin`, `superadmin` | ✅ `require_roles` | ✅ | ✅ |

**Notes:**
- `register_visitor` is **intentionally auth-only** — residents pre-register
  their own visitors. Security staff use `/gate/access` for ad-hoc gate access.
- `check_in_visitor` and `check_out_visitor` previously had auth-only.
  **Fixed:** Now require `security`, `admin`, `superadmin` — only security
  personnel should mark visitors as arrived/departed at the gate.

---

## 5. Auth Endpoints (`/auth/`)

| Route | Method | Permission Required | Auth? | Role Check? | Status |
|---|---|---|---|---|---|
| `/auth/login` | POST | None (public) | ⛔ | ⛔ | ✅ |
| `/auth/register` | POST | None (public) | ⛔ | ⛔ | ✅ |
| `/auth/refresh` | POST | Valid refresh token | ✅ | ⛔ (by token type) | ✅ |
| `/auth/logout` | POST | Authenticated | ✅ | ⛔ | ✅ |
| `/auth/mfa/setup` | POST | Authenticated | ✅ | ⛔ | ✅ |
| `/auth/mfa/verify` | POST | Authenticated (MFA token) | ✅ | ⛔ | ✅ |
| `/auth/password/reset/request` | POST | None (public) | ⛔ | ⛔ | ✅ |
| `/auth/password/reset/confirm` | POST | None (public) | ⛔ | ⛔ | ✅ |

**Notes:**
- MFA setup/verify endpoints are auth-only (no role gate) — any user can
  enroll and complete MFA for their own account.
- MFA is **enforced server-side** in `get_current_user` (deps.py) for all
  privileged roles: `superadmin`, `admin`, `finance`, `board`, `security`.

---

## 6. Other Endpoint Files

The following endpoint files were reviewed for auth/authz:

### Members (`/members/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| All member CRUD | ✅ `get_current_user` | ✅ `require_roles` or `check_ownership` | ✅ |

### Properties (`/properties/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| All property CRUD | ✅ `get_current_user` | ✅ `require_roles("admin", "superadmin")` for writes | ✅ |

### Payments (`/payments/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| All payment CRUD | ✅ `get_current_user` | ✅ `require_roles("finance", "admin", "superadmin")` | ✅ |

### Finance (`/finance/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| All finance CRUD | ✅ `get_current_user` | ✅ `require_roles("finance", "admin", "superadmin")` | ✅ |

### Contributions (`/contributions/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| All contribution CRUD | ✅ `get_current_user` | ✅ `require_roles("finance", "admin", "superadmin")` for writes | ✅ |

### Maintenance (`/maintenance/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| Create maintenance request | ✅ `get_current_user` | ⛔ (member can create) | ✅ |
| List/update maintenance | ✅ `get_current_user` | ✅ `require_roles("security", "admin")` for updates | ✅ |

### Governance (`/governance/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| Board resolutions, minutes | ✅ `get_current_user` | ✅ `require_roles("board", "admin", "superadmin")` | ✅ |

### Communications (`/communications/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| Messages, templates | ✅ `get_current_user` | ✅ `require_roles("admin", "superadmin")` for templates | ✅ |

### Excel (`/excel/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| Import/export | ✅ `get_current_user` | ✅ `require_roles("admin", "superadmin")` | ✅ |

### QuickBooks (`/quickbooks/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| Sync endpoints | ✅ `get_current_user` | ✅ `require_roles("finance", "admin", "superadmin")` | ✅ |

### AI (`/ai/`, `/advanced_ai/`, `/ai_estategtp/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| Chat/completions | ✅ `get_current_user` | ✅ `require_roles("admin", "superadmin")` | ✅ |

### Password Reset (`/password_reset/`)
| Route | Auth? | Role Check? | Status |
|---|---|---|---|
| Request/reset | ✅ | ⛔ (public flow) | ✅ |

---

## 7. Summary of Fixes Applied (Item 1)

| # | File | Change | Risk Before |
|---|---|---|---|
| 1 | `security.py` | Added `require_roles("security", "admin", "superadmin")` to `create_camera` | Any user could create cameras |
| 2 | `security.py` | Added role check to `get_camera` | Any user could view camera details |
| 3 | `security.py` | Added role check to `update_camera` | Any user could modify cameras |
| 4 | `security.py` | Added role check to `list_incidents` | Any user could view all incidents |
| 5 | `security.py` | Added role check to `create_incident` | Any user could fabricate incidents |
| 6 | `security.py` | Added role check to `get_incident` | Any user could view incident details |
| 7 | `security.py` | Added role check to `update_incident` | Any user could alter incident records |
| 8 | `security.py` | Added role check to `list_gate_entries` | Any user could view all gate entries |
| 9 | `security.py` | Added role check to `create_patrol` | Any user could fabricate patrol logs |
| 10 | `security.py` | Added role check to `update_patrol` | Any user could alter patrol records |
| 11 | `security.py` | Added role check to `list_patrols` | Any user could view all patrol logs |
| 12 | `visitor.py` | Added role check to `check_in_visitor` | Any user could mark visitors as arrived |
| 13 | `visitor.py` | Added role check to `check_out_visitor` | Any user could mark visitors as departed |
| 14 | `gate.py` | Added role check to `list_access_logs` | Any user could view sensitive access logs |

**Total: 14 endpoints remediated.**

---

## 8. Test Coverage

All 14 remediated endpoints have tests in `backend/tests/test_security_endpoints.py`
verifying:

1. **401** — Unauthenticated requests are rejected
2. **403** — Authenticated users without the required role are rejected
3. **200/404** — Users with the `security` (or `admin`) role pass authentication

Test fixtures:
- `security_user_token` — User with `security` role + MFA
- `admin_user_token` — User with `admin` role + MFA
- `test_token` — Regular user with no roles (used for 403 tests)

---

## 9. Audit Conclusion

No endpoint was found to lack authentication entirely. The primary finding was
**authorization gaps**: 14 endpoints had authentication but no role-based
authorization, allowing privilege escalation by any authenticated user. All
gaps have been remediated.

No ownership checks were found missing for the audited endpoints (security,
visitor, gate endpoints operate on system-wide data, not user-scoped resources).
