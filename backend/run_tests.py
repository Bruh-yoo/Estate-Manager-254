#!/usr/bin/env python
"""Test runner with proper RSA key environment for SQLite-based tests."""
import os
import subprocess
import sys

# Generate or use test RSA keys for RS256 signing
PRIVATE_KEY = """-----BEGIN PRIVATE KEY-----
MIIEvgIBATANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQC94XNmOqrjvXAH
f+NuLHs1RBxgZ+4sBXQpT+eEkYpDKXmR0zy91Yz93VKfJqcsiokTLNLAyozEVtq5
j72iHZqeOCu63UpTAiPhfpSADIBByQUfxWaLYuAw2NZ8vr1UY5aCvCt3IxlnaY+P
ujTr+pOG6MzLSPPvG8LjELwygUjW/2CqeNnLgZfZ0OlOR4BTnRU7ZPWGdOzm0+Qj
MdWTcTE8QDigbBIRsQVjEnkxINU8QuQ1KFXWFkA35q/cX1WwQlfJZPnjdCq5iyFw
e1TUoNn8ALWXsAUkRPG144WOWXaT82jwv6fm/p7LCgKDxClmSK093b4rEN/zBBgh
fVHpBoa3AgMBAAECggEAKged3hqMd2umwRo3UttIuG0npNVMfHUGleBofEkk5CHp
lXQ/BTwgVc8oKy9IoMzXcWfzunmx8z75Egjbx+DapM/ZsD14zLdk1vL7h4WQ7mF
x1cQEDlmK5nLvFgSG3xhw/V334qm5GOS0fsjHLrd7eZY8oRm7l3kQROivMEuSNxj
w3ovW06SW6s1IwBKQ+nCBNaKyHjgZDgIoCCRdoJz19bgLDawUIONQnGWU9lWKDq2
antb6CiIDoG+WXWnPl76VPlRlGKHfx9ltZY5Maf5kzbmPHVjQ6bz+4fRgwHE0kPS
veQyZ9ECdOmUos8NGZdkcT2aNISAQxd6DQSzrvBrQQKBgQDdrJsXWJhOWdmTPimp
2+dVRtHpaK1iX02hVbCNdEm7ttStKMqN2Py0dTzr2rX6xKLJ/7nnrooJsqwEDN+o
cEdc0KyiHLFbULLHz222ILie9Dw/jMzGlGD9/96uPf9YOUSie5LgrlbMykp1S519
RVd0jHrBi0fs0mGDV6vI3LQ2wQKBgQDbSIPbyBrNavAziEuyw3yk/RjR/GocMC4/
e3NdgkD6x4FWxWDdgRZDLpEqB1rSHDJ+H8O2b/behYzka1v7SSKqXBbTS3msV32s
MS34oqUoeI0w1R1BfaXtpkNvZqu9fOFsOTXqDEYw27uCcphyJWX5owwniAcyDBJi
Bq3v8CDTdwKBgQC/iWu8oWWAlawkyNqRFRxul7G6nyLpU/WsyHCz2N3430ImmI9k
PzAi8QYBuMny8sLCDT9hy3MkbAiruz/pt5JBxWDU9jvc7f58HWPrsZw0ZE5Gju9F
SmIANnz/Szx9y4Xday7/CkSf0M7DSOG8oxSs9NEAuMsd+q4dIbyh4umoQQKBgCq3
urAzED2aKobvc0e023BMuewWTxmErU3Cn9vEhyITgXfE5bTg89RMmwzj9+Zchd2a
FIdS0nXQ8HyDCZ0vRyiG3g91cZOIS7wirID2NlRm/6JWsedTMeLU8+gcyTIVxNhP
YNhiYb4c4C9uYZJDBNWX1MNStYwjW+VqxbGrRsnLAoGBANckQrxayXffRLStyfqf
7AsTOQLFVlqGc8YkPK5mOF+sXjADoPg5HckY9eWzaS/j9dYWywx3gRrUXJeVU0rH
nB/r4pej/jrweWDVWvzqL31Ie+5nOtugp3y9qbSyjNMDkZVouE3XP11/ot/1IOaK
MQCho/fJuqosksD05SScIcWd
-----END PRIVATE KEY-----"""

PUBLIC_KEY = """-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAveFzZjqm471wB3/jbix7
NUQcYGfuLAV0KU/nhJGKQyl5kdM8vdWM/d1SnyanLIqJEyzSwMqMxFbauY+9oh2a
njgrut1KUwIj4X6UgAyAQckFH8Vmi2LgMNjWfL69VGOWgrwrdyMZZ2mPj7o06/qT
hujMy0jz7xvC4xC8MoFI1v9gqnjZy4GX2dDpTkeAU50VO2T1hnTs5tPkIzHVk3Ex
PEA4oGwSEbEFYxJ5MSDVPELkNShV1hZAN+av3F9VsEJXyWT543QquYshcHtU1KDZ
/AC1l7AFJETxteOFjll2k/No8L+n5v6eywoCg8QpZkitPd2+KxDf8wQYIX1R6QaGt
wIDAQAB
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
