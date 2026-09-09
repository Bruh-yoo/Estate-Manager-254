#!/usr/bin/env python
"""Test runner with proper RSA key environment for SQLite-based tests."""
import os
import subprocess
import sys

# Generate or use test RSA keys for RS256 signing
# Keys are generated once and embedded for reproducible test runs.
# The private key is used solely for local/test JWT (RS256) signing.
PRIVATE_KEY = """-----BEGIN PRIVATE KEY-----
MIIEvAIBADANBgkqhkiG9w0BAQEFAASCBKYwggSiAgEAAoIBAQDUM2QGjeUVCXi1
bzcgPUK5piM9i0eNZqurbITvxAlr/LljZyM/0UZod4XTX2+1N6EFLnCGeIa7yDg+
aDexEMSeySA8ztX8HDb4UULK82YkTpbekKBwv08YTTTp+61Ej/4Hweqo6N4m69m8
O/3vS3XJhQ79TYNTCSWCxkHtFwLfB0sTNB+7XxXM2j94zFOPwP1tZFjA2JhpmRz3
7YHReHuJMevJdO8Nyak+ouWCviKfa2v2/SoA9Ub97cXjJHCq8XECeS2YQ2Cs4Eua
EMSWt7EFDLWWRfyV6A4SCrhju8rDwEMteaPPoz0aqJnr/xr5XnGn3/kR5i886DZy
POXPgSTHAgMBAAECggEAXPtr0AdrIw20a+QgxqqxS0IGXRhjsQ0VGheCJMHE0yG5
ZloyMuuTq4D8DgPaohCPKQMRYYr8ltoD8yydgqPzVBSTYLHNSBxg5exNlTqUPkKF
j17WPrFFikOCdSjH4qwpxuJs3bi0Z1+fWAD9o1ZwdW4thEbrzX3LhwMyrh4QLwNp
y+ekoAyb5jPpGyFtUqOyn4TGFiPD8SuECX20SVXMBEedjEIgfUQKjYWN9SGHnYgy
RX/xcECPHCCX8E3ntOmgYZgdEGmD+nG06M21yGSAnQNExTs8AeQ0dMKsmQdS8g7J
Q3LcGBQSyKN5JUuR2spaNKnAHNIgLJ1IBAPCNTPOyQKBgQDusA7rlvpomVMFCoVY
Lnm0rRyr0dcSuuPYstkJiwwRaNYRnUU+nM9uZL6foQKRflpiytLrz1Oy/aosRqEP
xmCKq3/Tyk0Y+LzPqFCioVox/TYpxeCclu2w4luKt3xKjs8sr0lPJZeIef5JKXOe
S1wxvq0p0Y8D5JbOe3IF5WnDRQKBgQDjl4YC5FAsaf01wBBU33SKieybkZv1KOxC
Rd3jSQ10DDKCCQezXuci7+11qq5JVKFR75/KiMxGlvDhjY5RC1mytFvXlacCFw6+
5a7+XJNgOeT9XQ8iGdg6G5Jj2XIXXjEgmZdTL1pVWePg+2ncIkMRTiyf9psbfP9X
fwSoMJHimwKBgHNEQKBTE/Cpgqcfko+oOgwfwYXUW3nnGRtQG3H5XUWXDDILciIv
lhjovAnYtqXOkBW/fyZzxCbfS2wAW82DbqHo+l0sCBl0HbJmxTIUm7siXiLENZlJ
ZdYTKkQOIg7bcn9Q0yVOsSQuTbfFNdmO6SH4xCU610b5AD8M7F6ekHnFAoGAP1CP
/430n+Z8gs+Du5jOmxvzrvO7J2DTGTzGlcxk6bva8UIB2my0cIu+y9VH1y6sEldP
ZNDZw2mKabUvumwl8Aks47TGWVaAy6qqHCk09rgkdDfHVf1Koh+5gf2kN8wEbsVL
y+CIiOYQ9y36LTt63P2afIXmcKc9geHcMc4RR7ECgYBgphRSPWmqOf8vktDqFi0L
JFpycKMxafxjvMY2nVgkm2hX3dk3rNR+8pOWiia8O73afM/zX0pafzHE4Swm+kbX
n72LA/dFKPEzOTELdCKyY7/xp0ToY3StvgoC9VVlbPXGTGbP/cmKhK7GAqmzEoJp
BYcOcVpUTeKSPJoa0C1oKA==
-----END PRIVATE KEY-----"""

PUBLIC_KEY = """-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA1DNkBo3lFQl4tW83ID1C
uaYjPYtHjWarq2yE78QJa/y5Y2cjP9FGaHeF019vtTehBS5whniGu8g4Pmg3sRDE
nskgPM7V/Bw2+FFCyvNmJE6W3pCgcL9PGE006futRI/+B8HqqOjeJuvZvDv970t1
yYUO/U2DUwklgsZB7RcC3wdLEzQfu18VzNo/eMxTj8D9bWRYwNiYaZkc9+2B0Xh7
iTHryXTvDcmpPqLlgr4in2tr9v0qAPVG/e3F4yRwqvFxAnktmENgrOBLmhDElrex
BQy1lkX8legOEgq4Y7vKw8BDLXmjz6M9GqiZ6/8a+V5xp9/5EeYvPOg2cjzlz4Ek
xwIDAQAB
-----END PUBLIC KEY-----"""

os.environ["PYTEST_ALLOW_SQLITE"] = "1"
os.environ["SECRET_KEY"] = "test-secret-key-for-testing-only-32-bytes"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-key-for-testing-only"
os.environ["JWT_ALGORITHM"] = "RS256"
os.environ["JWT_PRIVATE_KEY"] = PRIVATE_KEY
os.environ["JWT_PUBLIC_KEY"] = PUBLIC_KEY
os.environ["ENVIRONMENT"] = "test"
os.environ["SMTP_HOST"] = "localhost"
os.environ["SMTP_USER"] = "test@example.com"
os.environ["SMTP_PASSWORD"] = "test"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["MPESA_CONSUMER_KEY"] = "test"
os.environ["MPESA_CONSUMER_SECRET"] = "test"
os.environ["MPESA_BUSINESS_SHORTCODE"] = "test"
os.environ["MPESA_PASSKEY"] = "test"
os.environ["FRONTEND_URL"] = "http://localhost:3000"

# Clear cached settings
if "app.core.config" in sys.modules:
    del sys.modules["app.core.config"]
if "app.core.security" in sys.modules:
    del sys.modules["app.core.security"]

# Run pytest
result = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/"] + sys.argv[1:],
    cwd=os.path.dirname(os.path.abspath(__file__)),
    env=os.environ.copy(),
)
sys.exit(result.returncode)
