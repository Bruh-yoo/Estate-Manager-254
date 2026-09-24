# Tests

Root test suite for Estate Manager.

## Purpose

This directory contains integration and end-to-end tests for the Estate Manager platform, including:
- Cross-module integration tests
- End-to-end API tests
- Performance and load tests
- Security tests
- Test utilities and fixtures

## Test Status (2026-09-22)

### Backend Tests
- Total: 193 tests
- Passing: 186 (96.4%)
- Failing: 7 (BOLA/IDOR and RBAC tests)

### Security Tests
- Total: 125 tests
- Passing: 125 (100%)

### Evidence

See backend/baseline_test_results.txt for full test results with coverage.

## Related Documentation

- See docs/ENTERPRISE_SPECIFICATION.md for the product specification
- See docs/standards/TESTING_STANDARDS.md for testing standards
- See backend/tests/ for backend unit tests
