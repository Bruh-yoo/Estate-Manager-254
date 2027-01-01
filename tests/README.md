# Tests

Test code is located in several workspaces:

- Backend: `backend/tests/`
- Frontend: `frontend/src/__tests__/`
- RAG integration: `tests/integration/test_rag_service.py`

This top-level `tests/` directory contains the RAG integration test and a
placeholder file; it is not a complete end-to-end or performance test suite.
Do not rely on historical test counts as current results.

The full database-backed backend suite and 80% coverage requirement have not
been verified in the current environment. Do not run database-backed tests
until the database target and restricted test role are proven safe. See
[backend test safety](../backend/README.md).
