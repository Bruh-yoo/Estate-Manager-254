# AI Services

## Release Notes (2026-08-04)

### Verified Repository Baseline
- The AI service workspace remains a structured repository area for orchestration, retrieval, analytics, and forecasting components
- The live repo runtime proof point is the Next.js frontend on `http://localhost:4028` and the PostgreSQL-backed FastAPI auth path
- Current docs now describe the repository’s active service surface and implementation structure rather than a future-only placeholder plan

## Purpose

AI services provide:
- **RAG (Retrieval-Augmented Generation)** - Document and knowledge base querying
- **Analytics Service** - Predictive analytics and forecasting
- **Data Quality Service** - Automated data validation and cleansing
- **Risk Assessment Service** - Security and financial risk analysis
- **Forecasting Service** - Revenue and expense forecasting

## Planned Structure

```
ai/services/
├── rag_service.py           # Retrieval-augmented generation
├── analytics_service.py     # Predictive analytics
├── data_quality_service.py  # Data validation
├── risk_service.py          # Risk assessment
├── forecast_service.py      # Financial forecasting
└── __init__.py
```

## Implementation Notes

- Services will integrate with Pinecone/Weaviate for vector storage
- OpenAI embeddings for document processing
- Async processing for large datasets
- Configurable model parameters