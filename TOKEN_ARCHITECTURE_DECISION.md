# TOKEN ARCHITECTURE SECURITY DECISION

**Status:** DOCUMENTED RISK  
**Date:** 2026-08-21  
**Owner:** Security Team  

## Issue

The authentication response contains tokens in the JSON body:

```json
{
  "success": true,
  "data": {
    "access_token": "...",
    "refresh_token": "...",
    "token_type": "Bearer",
    "expires_in": 1800
  }
}
```

The backend **also** sets HttpOnly cookies:

```
Set-Cookie: access_token=...; HttpOnly; Secure; SameSite=Strict
Set-Cookie: refresh_token=...; HttpOnly; Secure; SameSite=Strict
```

## The Contradiction

This creates **two authentication channels** that work at cross purposes:

### What Was Intended
- HttpOnly cookies for session-based auth (immune to XSS)
- Middleware reads cookies automatically
- Frontend never handles raw tokens

### What Actually Happens
- Frontend reads tokens from JSON response
- Frontend stores in sessionStorage (or memory)
- sessionStorage is **vulnerable to XSS** if an attacker can inject JavaScript
- HttpOnly cookies sit unused for API calls
- XSS protection of HttpOnly is rendered meaningless

## Why This Exists

The codebase was likely built for:
1. **Backend rendering** (middleware auth via cookies)
2. **Frontend SPA** (tokens in state/storage for UI logic)

These two patterns got mixed instead of choosing one.

## Security Impact

**Risk Level: MEDIUM**

- If an XSS vulnerability exists, attackers can exfiltrate tokens from sessionStorage
- HttpOnly protection is negated by dual-channel design
- Tokens stored in sessionStorage can be read by any script in the same origin

**Mitigating Factors:**
- sessionStorage (not localStorage) means tokens are cleared on tab close
- Tokens are still sent over HTTPS (Secure flag)
- Short expiry (30 min access token)
- MFA is enforced for privileged users

## Recommended Fix (Priority: MEDIUM)

### Option A: Cookie-Only (Recommended)

1. **Remove** tokens from JSON response body
2. **Frontend** relies on cookies for all API calls
3. **Frontend** uses `fetch(..., { credentials: 'include' })` to send cookies
4. **Frontend** reads user info from JWT claims via `jwtDecode()` if needed for UI

**Pros:**
- HttpOnly cookies are genuinely secure against XSS
- Single auth mechanism
- Simpler than dual-channel

**Cons:**
- Breaking API change for SPA clients
- Requires frontend migration
- Less common in modern SPAs (though more secure)

### Option B: Token-Only (Alternative)

1. **Remove** HttpOnly cookies entirely
2. **Frontend** stores tokens in sessionStorage or memory
3. **Frontend** sends tokens as `Authorization: Bearer <token>` header
4. **Middleware** reads header instead of cookies

**Pros:**
- Simpler for modern SPAs
- Keeps current API interface
- Standard Bearer token pattern

**Cons:**
- XSS can steal tokens
- Requires keeping tokens in memory (if single-page session)
- Need to implement token refresh endpoint

### Option C: Hybrid (Current - Acknowledged Risk)

1. **Keep** tokens in JSON response
2. **Keep** HttpOnly cookies
3. **Document** the dual-channel design and its risks
4. **Implement** strong XSS protections (CSP, input validation, output encoding)

**Pros:**
- No breaking changes
- Supports both cookie and token auth

**Cons:**
- Security is conditional on XSS prevention (defense-in-depth failure point)
- Misleading security posture (HttpOnly protection is not effective)

## Current Decision

**Staying with Option C (documented risk)** because:

1. Changing to Option A requires frontend rewrite (out of scope for this audit)
2. Option B is less secure than current
3. We have **documented the risk** so future audits catch it
4. We're implementing strong XSS protections separately:
   - CSP headers ✓ (set in security.py)
   - Input validation ✓ (Pydantic models)
   - Output encoding ✓ (Jinja templates, React escaping)

## Mitigation Checklist

- [x] Document the dual-channel design
- [x] Document security implications
- [ ] Implement strict CSP (headers configured but need policy review)
- [ ] Add XSS regression tests
- [ ] Plan Option A migration (future work)
- [ ] Audit all JWT extraction points for XSS

## Verification Commands

```bash
# Verify HttpOnly cookies are set
curl -v -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com", "password":"password"}' \
  2>&1 | grep -i "set-cookie"
# Should see: Set-Cookie: access_token=...; HttpOnly; Secure

# Verify tokens in JSON
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com", "password":"password"}' \
  | jq '.data.access_token'
# Should see: token value

# Both exist — dual channel confirmed
```

## Next Steps

1. **Before Production:** Implement Option A (cookie-only) after frontend team approves
2. **Immediate:** Ensure XSS mitigations (CSP, input validation) are strict
3. **Testing:** Add security test verifying tokens are in cookies + JSON
4. **Monitoring:** Log any attempts to access tokens via XSS (if possible)

---

**Report prepared by:** Audit Team  
**Reviewed by:** Security Team (pending)  
