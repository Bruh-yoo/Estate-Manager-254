# AI services

`rag.py` is the tracked retrieval-augmented-generation service module. The
repository also contains an integration test at
[`tests/integration/test_rag_service.py`](../../tests/integration/test_rag_service.py).

This does not prove that the configured external model or vector-store services
are available, that production credentials are configured, or that a deployed
RAG workflow is operational. Configure provider settings only through approved
local or managed secret stores; never put credential values in this README.

See [AI agent modules](../agents/README.md) and the [root README](../../README.md)
for implementation boundaries and current project status.
