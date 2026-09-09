#!/usr/bin/env python3
"""Test production config enforcement."""
import os
import sys

# Test 1: Development should work
os.environ.pop("ENVIRONMENT", None)
try:
    from app.core.config import Settings
    s_dev = Settings()
    print(f"[PASS] Development config loaded: ENVIRONMENT={s_dev.ENVIRONMENT}")
except Exception as e:
    print(f"[FAIL] Development config failed: {e}")
    sys.exit(1)

# Test 2: Production with missing keys should fail
os.environ["ENVIRONMENT"] = "production"
os.environ.pop("JWT_PRIVATE_KEY", None)
os.environ.pop("JWT_PUBLIC_KEY", None)
os.environ.pop("SECRET_KEY", None)

try:
    # Force reimport to get fresh settings
    import importlib
    import app.core.config
    importlib.reload(app.core.config)
    s_prod = app.core.config.Settings()
    print(f"[FAIL] Production config should have failed but didn't!")
    sys.exit(1)
except ValueError as e:
    error_msg = str(e)
    if "JWT_PRIVATE_KEY" in error_msg:
        print(f"[PASS] Production config correctly failed: {error_msg[:80]}...")
    else:
        print(f"[FAIL] Production config failed with wrong error: {error_msg}")
        sys.exit(1)
except Exception as e:
    print(f"[FAIL] Production config failed with unexpected error: {e}")
    sys.exit(1)

print("\n[PASS] All config validation tests passed!")
