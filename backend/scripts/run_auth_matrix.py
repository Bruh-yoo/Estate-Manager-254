import json
import os
import sys

import requests

API_URL = os.environ.get("NEXT_PUBLIC_API_URL", "http://localhost:8000")
users = [
    ("test_admin@example.com", "Temporary-Test-Password-123!"),
    ("test_finance@example.com", "Temporary-Test-Password-123!"),
    ("test_board@example.com", "Temporary-Test-Password-123!"),
    ("test_security@example.com", "Temporary-Test-Password-123!"),
    ("test_member@example.com", "Temporary-Test-Password-123!"),
]

routes = [
    ("/api/v1/finance/summary", "finance"),
    ("/api/v1/contributions", "finance"),
    ("/api/v1/payments", "finance"),
    ("/api/v1/members", "members"),
    ("/api/v1/reports", "board"),
    ("/api/v1/security/incidents", "security"),
]

session = requests.Session()

print("API_URL=", API_URL)

for email, pwd in users:
    print("\n--- LOGIN ATTEMPT:", email, "---")
    try:
        r = session.post(
            f"{API_URL}/api/v1/auth/login", json={"email": email, "password": pwd}, timeout=10
        )
    except Exception as e:
        print("LOGIN_ERROR", e)
        continue
    print("LOGIN_STATUS:", r.status_code)
    try:
        j = r.json()
    except Exception:
        j = None
    print("RESPONSE_JSON:", json.dumps(j) if j else r.text[:500])
    token = None
    if isinstance(j, dict) and j.get("access_token"):
        token = j.get("access_token")
        print("ACCESS_TOKEN_PRESENT True len=", len(token))
    else:
        print("ACCESS_TOKEN_PRESENT False")
    set_cookie = "set-cookie" in (h.lower() for h in r.headers.keys())
    print("SET_COOKIE_PRESENT:", set_cookie)

    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    # try routes
    for path, role_hint in routes:
        url = f"{API_URL}{path}"
        try:
            rr = session.get(url, headers=headers, timeout=10)
            status = rr.status_code
            body = rr.text[:300]
        except Exception as e:
            status = "ERROR"
            body = str(e)
        print(f"ROUTE {path} -> {status}")

    # attempt a protected member read by id (0) to test 403 vs 404
    try:
        rr = session.get(f"{API_URL}/api/v1/members/1", headers=headers, timeout=10)
        print("MEMBER_BY_ID /api/v1/members/1 ->", rr.status_code)
    except Exception as e:
        print("MEMBER_BY_ID ERROR", e)

print("\nDONE")
