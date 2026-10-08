import http.client
import json

creds = {"email": "test_admin@example.com", "password": "Temporary-Test-Password-123!"}


def login_and_me(email, password):
    conn = http.client.HTTPConnection("localhost", 8000)
    payload = json.dumps({"email": email, "password": password})
    conn.request("POST", "/api/v1/auth/login", payload, {"Content-Type": "application/json"})
    r = conn.getresponse()
    body = r.read().decode()
    print("LOGIN_STATUS", r.status)
    print("LOGIN_BODY", body)
    try:
        data = json.loads(body)
    except Exception as e:
        print("LOGIN_JSON_PARSE_ERROR", e)
        return
    token = data.get("access_token")
    if not token:
        print("NO_ACCESS_TOKEN_RETURNED")
        return
    conn2 = http.client.HTTPConnection("localhost", 8000)
    conn2.request("GET", "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    r2 = conn2.getresponse()
    print("ME_STATUS", r2.status)
    print("ME_BODY", r2.read().decode())


if __name__ == "__main__":
    login_and_me(creds["email"], creds["password"])
