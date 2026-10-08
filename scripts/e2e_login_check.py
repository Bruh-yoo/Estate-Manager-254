import http.client
import json


def do_login(email, password):
    conn = http.client.HTTPConnection("localhost", 8000)
    payload = json.dumps({"email": email, "password": password})
    conn.request("POST", "/api/v1/auth/login", payload, {"Content-Type": "application/json"})
    r = conn.getresponse()
    body = r.read().decode()
    print("LOGIN", email, "STATUS", r.status)
    try:
        data = json.loads(body)
    except Exception as e:
        print("LOGIN PARSE ERROR", e, body)
        return None
    token = data.get("access_token")
    print("ACCESS_TOKEN_PRESENT", bool(token))
    return token


def call_me(token):
    conn = http.client.HTTPConnection("localhost", 8000)
    conn.request("GET", "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    r = conn.getresponse()
    body = r.read().decode()
    print("ME STATUS", r.status)
    print("ME BODY", body)


if __name__ == "__main__":
    users = [
        "test_admin@example.com",
        "test_finance@example.com",
        "test_board@example.com",
        "test_security@example.com",
        "test_member@example.com",
    ]
    for u in users:
        token = do_login(u, "Temporary-Test-Password-123!")
        if token:
            call_me(token)
