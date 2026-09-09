#!/usr/bin/env python3
"""Test that production config enforcement works."""
import subprocess
import sys

# Test 1: Development should work (env var not set)
result_dev = subprocess.run(
    [sys.executable, "-c", "from app.core.config import Settings; print('OK')"],
    capture_output=True,
    text=True,
    env={"ENVIRONMENT": "development"}
)
if result_dev.returncode == 0 and "OK" in result_dev.stdout:
    print("[PASS] Development config loads successfully")
else:
    print(f"[FAIL] Development config: {result_dev.stderr}")
    sys.exit(1)

# Test 2: Production with missing JWT key should fail
result_prod = subprocess.run(
    [sys.executable, "-c", "from app.core.config import Settings; Settings()"],
    capture_output=True,
    text=True,
    env={"ENVIRONMENT": "production"},
    cwd="."
)
if result_prod.returncode != 0 and "JWT_PRIVATE_KEY" in result_prod.stderr:
    print("[PASS] Production config correctly rejects missing JWT_PRIVATE_KEY")
    print(f"       Error: {result_prod.stderr.strip()[:100]}...")
elif result_prod.returncode == 0:
    print(f"[FAIL] Production config should have failed but succeeded")
    sys.exit(1)
else:
    print(f"[FAIL] Production config failed with wrong error: {result_prod.stderr}")
    sys.exit(1)

print("\n[PASS] Config validation gates working correctly!")
