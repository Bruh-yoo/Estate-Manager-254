---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_standards:
  - "docs/standards/CODING_STANDARDS.md"
  - "docs/standards/API_STANDARDS.md"
---

# Testing Standards

## Overview

This document defines the testing standards for the Estate Manager project. All code must have corresponding tests to ensure quality and prevent regressions.

## Test Coverage Requirements

### Coverage Targets

- **Minimum Coverage**: 95% for all modules
- **Backend**: 95%+ coverage required
- **Frontend**: 90%+ coverage required
- **Critical Paths**: 100% coverage required

### Coverage Exclusions

The following are excluded from coverage requirements:

- `__repr__` methods
- `NotImplementedError` raises
- Debug-only code
- Third-party library wrappers

## Test Types

### Unit Tests

- Test individual functions and methods
- Mock external dependencies
- Run in isolation
- Fast execution (< 1 second per test)

```python
# Example unit test
import pytest
from app.services.member_service import MemberService

@pytest.mark.asyncio
async def test_create_member_success():
    """Test successful member creation."""
    service = MemberService(db=mock_db)
    member_data = MemberCreate(
        user_id=1,
        member_number="M001",
        phone="254712345678"
    )
    
    result = await service.create(member_data)
    
    assert result.id is not None
    assert result.member_number == "M001"
```

### Integration Tests

- Test component interactions
- Use test database
- Test API endpoints
- Verify data flow

```python
@pytest.mark.asyncio
async def test_get_members_endpoint():
    """Test members list endpoint."""
    response = client.get("/api/v1/members")
    
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert "items" in response.json()["data"]
```

### End-to-End Tests

- Test complete user flows
- Use test environment
- Verify UI interactions
- Test critical business scenarios

## Test Organization

### Python (pytest)

```
backend/tests/
├── conftest.py          # Shared fixtures
├── test_*.py           # Test files
├── unit/               # Unit tests
│   ├── test_services/
│   └── test_models/
├── integration/        # Integration tests
│   ├── test_api/
│   └── test_database/
└── e2e/               # End-to-end tests
```

### TypeScript (Jest)

```
frontend/tests/
├── unit/
├── integration/
└── e2e/
```

## Test Fixtures

### Database Fixtures

```python
@pytest.fixture
async def test_db():
    """Create test database session."""
    async with AsyncSession() as session:
        yield session

@pytest.fixture
def test_user():
    """Create test user."""
    return User(
        id=1,
        email="test@example.com",
        role="admin"
    )
```

### API Fixtures

```python
@pytest.fixture
def client():
    """Create test client."""
    from app.main import app
    return TestClient(app)
```

## Test Data

### Factory Pattern

Use factory-boy for test data generation:

```python
import factory
from app.models.member import Member

class MemberFactory(factory.Factory):
    class Meta:
        model = Member
    
    id = factory.Sequence(lambda n: n)
    member_number = factory.Sequence(lambda n: f"M{n:04d}")
    phone = "254712345678"
    status = "active"
```

### Test Data Management

- Use separate test database
- Clean up after each test
- Use transactions for isolation
- Never use production data

## Test Execution

### CI Pipeline

```yaml
# Run in CI
pytest --cov=app --cov-report=xml --cov-report=term-missing
```

### Local Development

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_member_service.py

# Run with coverage
pytest --cov=app tests/

# Run in watch mode
pytest-watch
```

## Mocking

### External Services

- Mock M-PESA API calls
- Mock email/SMS services
- Mock OpenAI API responses
- Use fixtures for consistent mock data

```python
@pytest.fixture
def mock_mpesa_client():
    """Mock M-PESA client."""
    with patch('app.services.payment.mpesa_client') as mock:
        mock.stk_push.return_value = {
            "status": "success",
            "transaction_id": "ABC123"
        }
        yield mock
```

## Performance Testing

### Load Testing

- Use locust for API load testing
- Target: 500+ concurrent users
- Response time: < 2 seconds (95th percentile)

### Stress Testing

- Test system limits
- Verify graceful degradation
- Test recovery procedures

## Security Testing

### Static Analysis

- **Tool**: bandit for Python
- **Integration**: CI pipeline
- **Thresholds**: No high/critical issues

### Dynamic Analysis

- **Tool**: OWASP ZAP
- **Scope**: All authenticated endpoints
- **Schedule**: Weekly scans

## Related Documents

- [Coding Standards](CODING_STANDARDS.md)
- [API Standards](API_STANDARDS.md)
- [Security Standards](SECURITY_STANDARDS.md)