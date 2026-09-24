import os
import re

pats = [
    "def require_roles",
    "mfa_state",
    "from jose",
    "import jose",
    "pending_mfa_secret",
    "assert_owner_or_privileged",
    "verify_csrf",
    "def verify_permission",
    "create_password_reset_token",
    "def logout_all",
    "storage_uri",
]
for root, _dirs, files in os.walk("app"):
    for f in sorted(files):
        if not f.endswith(".py"):
            continue
        p = os.path.join(root, f)
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        for pat in pats:
            if re.search(re.escape(pat), t):
                print(pat + " => " + p)
