from app.core.config import Settings

# Test 1: production mode - verify ANY required field is enforced
try:
    s = Settings.model_validate({
        "ENVIRONMENT": "production",
        "JWT_PRIVATE_KEY": "",
        "JWT_PUBLIC_KEY": "",
        "SECRET_KEY": "",
        "POSTGRES_PASSWORD": ""
    })
    print("FAIL: Production validation should have raised ValueError")
    exit(1)
except ValueError as e:
    error_str = str(e)
    if any(key in error_str for key in ["JWT_PRIVATE_KEY", "SECRET_KEY", "POSTGRES_PASSWORD"]):
        print(f"PASS: Production validation enforced at least one required field")
        print(f"      Error mentions: {[k for k in ['JWT_PRIVATE_KEY', 'SECRET_KEY', 'POSTGRES_PASSWORD'] if k in error_str]}")
    else:
        print(f"FAIL: Validation error doesn't mention required fields: {error_str[:100]}")
        exit(1)

# Test 2: Check that dev mode still works
try:
    s_dev = Settings(ENVIRONMENT="development")
    print(f"PASS: Development mode loads: env={s_dev.ENVIRONMENT}")
except Exception as e:
    print(f"FAIL: Dev mode failed: {e}")
    exit(1)

print("\nPASS: All validation enforcement tests passed!")
