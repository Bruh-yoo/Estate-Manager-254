"""
AI Services package for Estate Manager.

This package contains AI service implementations including:
- RAG system for document intelligence
- Analytics and forecasting services
- Data quality validation
- Risk assessment
"""

from .rag import RAGService, rag_service

__all__ = [
    "RAGService",
    "rag_service",
]
