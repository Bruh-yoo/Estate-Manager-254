"""
Security regression tests for remediation findings.

Covers the CRITICAL/HIGH findings from the red-team audit:
- Refresh-token revocation: logout and logout/all must invalidate refresh tokens.
- Re-login after logout must work (no session-revocation lockout).
- Password-reset tokens and refresh tokens must NOT authenticate normal API requests.
- Excel import authorization must be enforced server-side (admin allowed; member/anonymous denied).

These tests exercise the real authorization/MFA/token machinery — no security
control is mocked away.
"""

import asyncio
import io

import pytest
from httpx import AsyncClient

# Matches conftest.TEST_USER_PASSWORD default
PASSWORD = "testpassword123"


# ===========================================================================
# Logout / refresh-token revocation
# ===========================================================================


@pytest.mark.asyncio
async def test_logout_then_refresh_is_rejected(
    client: AsyncClient, test_user: dict
) -> None:
    """login -> refresh -> logout -> old refresh token must fail (401)."""
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    data = login.json().get("data") or login.json()
    access = data["access_token"]
    refresh = data["refresh_token"]

    csrf_headers = {"X-CSRF-Token": login.cookies.get("csrf_token", "")}

    # Sanity: refresh token works before logout.
    ok = await client.post("/api/v1/auth/refresh", headers=csrf_headers, json={"refresh_token": refresh})
    assert ok.status_code == 200, ok.text

    # Logout, passing the refresh token so its JTI is blacklisted server-side.
    out = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {access}"},
        json={"refresh_token": refresh},
    )
    assert out.status_code == 200, out.text

    # Replaying the same refresh token MUST now be rejected.
    after = await client.post("/api/v1/auth/refresh", headers=csrf_headers, json={"refresh_token": refresh})
    assert after.status_code == 401, (
        f"refresh after logout must be rejected, got {after.status_code}: {after.text}"
    )


@pytest.mark.asyncio
async def test_logout_all_invalidates_prior_refresh_token(
    client: AsyncClient, test_user: dict
) -> None:
    """logout/all -> previously issued refresh token must fail (401)."""
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    data = login.json().get("data") or login.json()
    access = data["access_token"]
    refresh = data["refresh_token"]

    out = await client.post(
        "/api/v1/auth/logout/all",
        headers={"Authorization": f"Bearer {access}"},
    )
    assert out.status_code == 200, out.text

    after = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert after.status_code == 401, (
        f"refresh after logout/all must be rejected, got {after.status_code}: {after.text}"
    )


@pytest.mark.asyncio
async def test_relogin_after_logout_succeeds(
    client: AsyncClient, test_user: dict
) -> None:
    """Session revocation must not permanently lock the user out.

    A fresh login after logout/all issues a token with iat >= revocation time
    and must be accepted (timestamp-based revocation semantics).
    """
    login1 = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": PASSWORD},
    )
    assert login1.status_code == 200, login1.text
    d1 = login1.json().get("data") or login1.json()

    out = await client.post(
        "/api/v1/auth/logout/all",
        headers={"Authorization": f"Bearer {d1['access_token']}"},
    )
    assert out.status_code == 200, out.text

    # Old access token is dead.
    old = await client.get(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {d1['access_token']}"},
    )
    assert old.status_code == 401, f"old token should be revoked, got {old.status_code}"

    # Cross a second boundary so the new token's iat is strictly after the
    # revocation timestamp (same-second re-login is rejected by design).
    await asyncio.sleep(1.1)

    login2 = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": PASSWORD},
    )
    assert login2.status_code == 200, (
        f"re-login after logout must succeed, got {login2.status_code}: {login2.text}"
    )
    d2 = login2.json().get("data") or login2.json()
    # Probe with an auth-only endpoint: /auth/logout only requires
    # get_current_user (no RBAC permission dependency), so a 200 proves the
    # fresh access token is accepted. /api/v1/members would additionally
    # require members:read, which this plain test user does not hold (403).
    new = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {d2['access_token']}"},
    )
    assert new.status_code == 200, (
        f"fresh token after re-login must be accepted, got {new.status_code}: {new.text}"
    )



# ===========================================================================
# Password-reset / refresh token scope isolation
# ===========================================================================


@pytest.mark.asyncio
async def test_password_reset_token_cannot_authenticate_api(
    client: AsyncClient, test_user: dict
) -> None:
    """A password-reset token must be rejected as a Bearer access token."""
    from app.core.security import create_password_reset_token

    reset = create_password_reset_token(subject=str(test_user["id"]))
    resp = await client.get(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {reset}"},
    )
    assert resp.status_code in (401, 403), (
        f"password-reset token must not authenticate normal API requests, "
        f"got {resp.status_code}: {resp.text}"
    )


@pytest.mark.asyncio
async def test_refresh_token_cannot_authenticate_api(
    client: AsyncClient, test_user: dict
) -> None:
    """A refresh token must be rejected as a Bearer access token."""
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": test_user["email"], "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    data = login.json().get("data") or login.json()
    refresh = data["refresh_token"]

    resp = await client.get(
        "/api/v1/members",
        headers={"Authorization": f"Bearer {refresh}"},
    )
    assert resp.status_code in (401, 403), (
        f"refresh token must not authenticate normal API requests, "
        f"got {resp.status_code}: {resp.text}"
    )


# ===========================================================================
# Excel import server-side authorization
# ===========================================================================

_CSV_BYTES = b"name,amount\nTest Row,10\n"


def _csv_file() -> dict:
    return {"file": ("rows.csv", io.BytesIO(_CSV_BYTES), "text/csv")}


@pytest.mark.asyncio
async def test_excel_import_anonymous_denied(client: AsyncClient) -> None:
    """Anonymous upload to Excel validate must be rejected (401)."""
    resp = await client.post("/api/v1/excel/validate", files=_csv_file())
    assert resp.status_code == 401, (
        f"anonymous Excel import must be denied, got {resp.status_code}"
    )


@pytest.mark.asyncio
async def test_excel_import_unauthorized_role_denied(
    client: AsyncClient, test_token: str
) -> None:
    """An authenticated non-admin user must be rejected (403) server-side."""
    resp = await client.post(
        "/api/v1/excel/validate",
        headers={"Authorization": f"Bearer {test_token}"},
        files=_csv_file(),
    )
    assert resp.status_code == 403, (
        f"unauthorized role must be denied, got {resp.status_code}: {resp.text}"
    )


@pytest.mark.asyncio
async def test_excel_import_admin_allowed(client: AsyncClient, admin_token: str) -> None:
    """An authorized admin role must pass the server-side authorization gate.

    Checks the request is NOT rejected for authz reasons (401/403). A 200
    (valid CSV) or 400 (validation) both prove the caller cleared the
    authorization dependency.
    """
    resp = await client.post(
        "/api/v1/excel/validate",
        headers={"Authorization": f"Bearer {admin_token}"},
        files=_csv_file(),
    )
    assert resp.status_code not in (401, 403), (
        f"authorized admin must not be blocked by authorization, "
        f"got {resp.status_code}: {resp.text}"
    )
