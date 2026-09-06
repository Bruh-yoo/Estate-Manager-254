# Tests

Root test suite for Estate Manager.

## Purpose

This directory contains integration and end-to-end tests for the Estate Manager platform, including:
- Cross-module integration tests
- End-to-end API tests
- Performance and load tests
- Security tests
- Test utilities and fixtures

## Related Documentation

- See [docs/ENTERPRISE_SPECIFICATION.md](../docs/ENTERPRISE_SPECIFICATION.md) for the product specification
- See [docs/standards/TESTING_STANDARDS.md](../docs/standards/TESTING_STANDARDS.md) for testing standards
- See [backend/tests/](../backend/tests/) for backend unit tests

## Implementation Status

**Verified test surface** - The root test suite is organized around integration and backend runtime checks, with the current proof path anchored by the Postgres-backed auth regression suite.