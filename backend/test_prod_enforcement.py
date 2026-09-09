from app.core.config import Settings

# Test production mode fails without keys
try:
    s = Settings(ENVIRONMENT='production')
    print("FAIL: Production config should have raised ValueError")
    exit(1)
except ValueError as e:
    if "JWT_PRIVATE_KEY" in str(e):
        print(f"PASS: Production config correctly enforced - {str(e)[:80]}...")
    else:
        print(f"FAIL: Wrong error: {e}")
        exit(1)
