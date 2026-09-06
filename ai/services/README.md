# AI Services

## Release Notes (2026-08-23)

### Verified Repository Baseline
- The AI service workspace remains a structured repository area for retrieval and augmentation work, with the current verified runtime baseline centered on the Next.js frontend and the PostgreSQL-backed FastAPI auth path.
- The implemented service in this repo is the RAG service scaffold (`ai/services/rag.py`), which uses the Weaviate client for vector storage.
- Current documentation reflects the live service surface rather than a future-only placeholder plan.

## Purpose

AI services provide:
- **RAG (Retrieval-Augmented Generation)** - Document and knowledge-base querying
- **AI orchestration** - Extensible service layer for future analytical and forecasting assistants

## Current Structure

```
ai/services/
├── __init__.py     # Service package exports
├── rag.py          # Implemented RAG service using Weaviate
└── README.md       # Service documentation
```

## Implementation Status

- **Implemented**: `rag.py` - retrieval-augmented generation service with chunking, embedding, and query flow
- **Planned**: additional analytics, data-quality, forecasting, and risk assistant modules are still future work and are not yet present in the repo

## Implementation Notes

- Vector storage uses Weaviate exclusively in the current implementation
- OpenAI embeddings are used for document processing and query generation
- Async processing and orchestration are designed for future expansion
- Model and retrieval parameters remain configurable via environment settings